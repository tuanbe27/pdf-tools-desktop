mod ocr;
#[cfg(all(windows,feature="formula-ort"))]
mod formula_codec;
#[cfg(all(windows,feature="formula-ort"))]
mod formula_worker;
mod pdf_text;
mod formula_check;
#[cfg(windows)]
mod formula_geometry;
#[cfg(windows)]
mod pdf_raster;
#[cfg(windows)]
mod pdf_route;
#[cfg(windows)]
mod resize;
use base64::{engine::general_purpose::STANDARD, Engine};
use serde::de::{Deserializer, Error, MapAccess, Visitor};
use serde_json::json;
use sha2::{Digest, Sha256};
use std::{collections::BTreeMap, env, fmt, fs, io::{Read, Write}, path::Path};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const PAGE: &str = include_str!("review.html");
const MAX_ROWS: usize = 200;
const MAX_JSON: u64 = 2 << 20;
const MAX_PNG: u64 = 2 << 20;

fn read_bounded(path: &Path, limit: u64) -> Result<Vec<u8>> {
    let mut buf = Vec::new();
    fs::File::open(path)?.take(limit + 1).read_to_end(&mut buf)?;
    if buf.len() as u64 > limit { return Err(format!("Too large: {}",path.display()).into()); }
    Ok(buf)
}

// Deserialize the flat map directly: default object decoding silently loses duplicate keys.
struct Predictions;
impl<'de> Visitor<'de> for Predictions {
    type Value = BTreeMap<String, String>;
    fn expecting(&self, f: &mut fmt::Formatter) -> fmt::Result { f.write_str("a flat map of crop IDs to predictions") }
    fn visit_map<A: MapAccess<'de>>(self, mut map: A) -> std::result::Result<Self::Value,A::Error> {
        let mut values = BTreeMap::new();
        while let Some((id, raw)) = map.next_entry::<String,String>()? {
            if id.len()>128 || raw.len()>16384 || values.len()>=MAX_ROWS * 2 {
                return Err(A::Error::custom("Too many or too long entries"));
            }
            if values.insert(id, raw).is_some() { return Err(A::Error::custom("Duplicate crop ID")); }
        }
        Ok(values)
    }
}
fn parse(bytes: &[u8]) -> Result<BTreeMap<String,String>> {
    let mut de = serde_json::Deserializer::from_slice(bytes.strip_prefix(b"\xef\xbb\xbf").unwrap_or(bytes));
    let map = de.deserialize_map(Predictions)?;
    de.end()?;
    Ok(map)
}

fn valid_png(bytes: &[u8]) -> bool {
    if bytes.len()<33 || &bytes[..16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" {return false}
    let width=u32::from_be_bytes(bytes[16..20].try_into().unwrap());
    let height=u32::from_be_bytes(bytes[20..24].try_into().unwrap());
    width>0 && height>0 && width.saturating_mul(height)<=8_000_000
}
fn kind(id: &str) -> Option<&'static str> {
    match (id.contains("-formula-"),id.contains("-text-")) {
        (true,false)=>Some("formula"),
        (false,true)=>Some("text"),
        _=>None,
    }
}
fn generate(predictions: &Path, crops: &Path, output: &Path, demo: bool, mixed: bool) -> Result<()> {
    generate_review(predictions, crops, output, demo, mixed, None)
}
fn generate_review(
    predictions: &Path, crops: &Path, output: &Path, demo: bool, mixed: bool, review_meta: Option<&Path>,
) -> Result<()> {
    let mut meta: BTreeMap<String, serde_json::Value> = match review_meta {
        Some(path) => serde_json::from_slice(&read_bounded(path, 8 << 20)?)?,
        None => BTreeMap::new(),
    };
    if output.extension().and_then(|x| x.to_str())!=Some("html") {
        return Err("Use a new .html path for output".into())
    }
    let mut predictions = parse(&read_bounded(predictions, MAX_JSON)?)?;
    let mut images = BTreeMap::new();
    // Only open regular PNGs discovered in this directory. Never build a path from a JSON key.
    for item in fs::read_dir(crops)? {
        let item = item?;
        let path = item.path();
        let Some(id) = path.file_stem().and_then(|x| x.to_str()) else {continue};
        if path.extension().and_then(|x| x.to_str())!=Some("png") || !matches!(kind(id),Some("formula")) && !(mixed && kind(id)==Some("text")) {continue}
        if !item.file_type()?.is_file() || id.len()>128 || !id.bytes().all(|x| x.is_ascii_alphanumeric()||b"-_".contains(&x)) {
            return Err(format!("Invalid formula crop: {}",path.display()).into())
        }
        images.insert(id.to_owned(),path);
        if images.len()>MAX_ROWS { return Err("Too many formula crops".into()); }
    }
    if images.is_empty(){return Err("No valid formula/text crop PNGs".into());}
    let mut rows = Vec::new();
    let mut total = 0;
    let mut empty = 0;
    for (id,path) in images {
        let bytes = read_bounded(&path,MAX_PNG)?;
        total += bytes.len();
        if !valid_png(&bytes) || total>32<<20 {return Err(format!("Invalid PNG header or batch too large at {id}").into())}
        let raw=predictions.remove(&id);
        if raw.as_deref().unwrap_or("").trim().is_empty(){empty+=1;}
        let review = meta.remove(&id);
        let mut row = json!({"id": id, "kind": kind(&id), "raw": raw, "hash":format!("{:x}",Sha256::digest(&bytes)), "png": STANDARD.encode(bytes)});
        if let Some(review) = review { row["review"] = review; }
        rows.push(row);
    }
    // Allow the combined OCR template (which also includes text samples).
    if !mixed { predictions.retain(|id,_| kind(id)!=Some("text")); }
    if !predictions.is_empty(){return Err(format!("{} unexpected prediction key(s) without a matching crop", predictions.len()).into())}
    if !meta.is_empty() { return Err("Dữ liệu soát không khớp danh sách vùng.".into()); }
    write_review_page(output,json!({"demo":demo,"rows":rows,"suggestionReview":review_meta.is_some()}))?;
    println!("{} crops; {} nonempty predictions; {} missing/blank; demo={demo}", rows.len(),rows.len()-empty,empty);
    Ok(())
}
fn write_review_page(output:&Path,data:serde_json::Value)->Result<()> {
    let safe = data.to_string().replace('<',r"\u003c").replace('>',r"\u003e").replace('&',r"\u0026");
    let (head,tail)=PAGE.split_once("<!--DATA-->").ok_or("Missing template marker")?;
    let mut file=fs::OpenOptions::new().write(true).create_new(true).open(output)?;
    file.write_all(head.as_bytes())?;
    file.write_all(safe.as_bytes())?;
    file.write_all(tail.as_bytes())?;
    file.sync_all()?;
    Ok(())
}
fn main() -> Result<()> {
    let args:Vec<_>=env::args_os().skip(1).collect();
    match args.as_slice(){
        #[cfg(all(windows,feature="formula-ort"))]
        [verb,variant,input,out] if verb=="formula-plusm" => formula_worker::run(variant,input.as_ref(),out.as_ref()),
        #[cfg(all(windows,feature="formula-ort"))]
        [verb,variant,input,out] if verb=="__formula-plusm-worker" => formula_worker::worker(variant,input.as_ref(),out.as_ref()),
        #[cfg(not(all(windows,feature="formula-ort")))]
        [verb,_,_,_] if verb=="formula-plusm" => Err("Chế độ công thức cần bản OCR Lab Windows được build với feature formula-ort.".into()),
        #[cfg(windows)]
        [verb,input,out,flag] if verb=="extract" && flag=="--route" => pdf_route::run(input.as_ref(),out.as_ref(),false),
        #[cfg(windows)]
        [verb,input,out,route,check] if verb=="extract" && route=="--route" && check=="--formula-check" => pdf_route::run(input.as_ref(),out.as_ref(),true),
        [verb,layout,plusm,out] if verb=="formula-check" => formula_check::run(layout.as_ref(),plusm.as_ref(),out.as_ref()),
        #[cfg(not(windows))]
        [verb,_,_,flag] if verb=="extract" && flag=="--route" => Err("Định tuyến và OCR PDF yêu cầu Windows.".into()),
        [verb,input,out] if verb=="extract" => pdf_text::extract(input.as_ref(),out.as_ref()),
        [verb,input] if verb=="--dev-lopdf-plain" => pdf_text::plain_dev(input.as_ref()),
        [verb,input,out,flags @ ..] if verb=="ocr-vie" => {
            let mut scan = false;
            let mut suggestions = false;
            for flag in flags {
                if flag=="--scan" && !scan { scan = true; }
                else if flag=="--suggestions" && !suggestions { suggestions = true; }
                else { return Err("Tùy chọn OCR không hợp lệ hoặc bị lặp.".into()); }
            }
            ocr::text(input.as_ref(),out.as_ref(),scan,suggestions)
        }
        [verb,pred,crops,out] if verb=="review" => generate(pred.as_ref(),crops.as_ref(),out.as_ref(),false,true),
        [pred,crops,out] => generate(pred.as_ref(),crops.as_ref(),out.as_ref(),false,false),
        [pred,crops,out,flag] if flag=="--demo" => generate(pred.as_ref(),crops.as_ref(),out.as_ref(),true,false),
        _ => Err("Usage: gon-pdf-ocr extract input.pdf new-output-dir [--route] | gon-pdf-ocr ocr-vie input.png|crops-dir new-output-dir [--scan] [--suggestions] | gon-pdf-ocr review predictions.json crops-dir new-review.html".into()),
    }
}

#[cfg(test)]
mod tests{
    use super::*;
    #[test] fn rejects_duplicates(){assert!(parse(br#"{"a":"x","a":"y"}"#).is_err());}
    #[test] fn rejects_unexpected_schema(){for x in [r#"{"a":null}"#,r#"{"a":3}"#,r#"["x"]"#,r#"{} []"#]{assert!(parse(x.as_bytes()).is_err());}}
    #[test] fn keeps_latex_and_whitespace(){
        assert_eq!(parse(br#"{"a":" \\frac{1}{2} "}"#).unwrap()["a"],r" \frac{1}{2} ");
    }
    #[test] fn png_guards(){ assert!(!valid_png(&[])); assert!(!valid_png(&[0xFF;35])); }
}