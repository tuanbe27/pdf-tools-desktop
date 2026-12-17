//! R6 optional check: compare tokens, never replace the raw prediction.
use std::{collections::BTreeMap, fs::{self, OpenOptions}, io::Write, path::Path};
use serde_json::{json,Value};
use crate::Result;

pub(crate) fn glyph_char(c:char)->Option<char>{
    Some(match c {
        '\u{2212}' | '\u{2010}' => '-',
        '\u{22c5}' | '\u{00b7}' => '·',
        '\u{1d434}'..='\u{1d44d}' => char::from_u32('A' as u32+c as u32-0x1d434)?,
        '\u{1d44e}'..='\u{1d467}' if c!='\u{1d455}' => char::from_u32('a' as u32+c as u32-0x1d44e)?,
        'ℎ' => 'h',
        _ if c.is_ascii_alphanumeric() || ('α'..='ω').contains(&c)
            || ('Α'..='Ω').contains(&c) || "+-!=<>≤≥≠≈×·÷.,:;()[]|/%∞±∓∑∫".contains(c) => c,
        _ => return None,
    })
}
fn command(name:&str)->Option<Option<char>>{
    let atom=match name{
        "alpha"=>'α',"beta"=>'β',"gamma"=>'γ',"delta"=>'δ',"epsilon"=>'ε',"zeta"=>'ζ',"eta"=>'η',
        "theta"=>'θ',"iota"=>'ι',"kappa"=>'κ',"lambda"=>'λ',"mu"=>'μ',"nu"=>'ν',"xi"=>'ξ',
        "pi"=>'π',"rho"=>'ρ',"sigma"=>'σ',"tau"=>'τ',"upsilon"=>'υ',"phi"=>'φ',"chi"=>'χ',
        "psi"=>'ψ',"omega"=>'ω',"Gamma"=>'Γ',"Delta"=>'Δ',"Theta"=>'Θ',"Lambda"=>'Λ',
        "Xi"=>'Ξ',"Pi"=>'Π',"Sigma"=>'Σ',"Upsilon"=>'Υ',"Phi"=>'Φ',"Psi"=>'Ψ',"Omega"=>'Ω',
        "times"=>'×',"cdot"=>'·',"div"=>'÷',"le"|"leq"=>'≤',"ge"|"geq"=>'≥',
        "ne"|"neq"=>'≠',"approx"=>'≈',"pm"=>'±',"mp"=>'∓',"infty"=>'∞',"sum"=>'∑',"int"=>'∫',
        "frac"|"tfrac"|"dfrac"|"sqrt"|"vec"|"overrightarrow"|"mathrm"|"mathbf"|"mathit"|
        "mathtt"|"mathsf"|"displaystyle"|"textstyle"|"scriptstyle"|"boldsymbol"|
        "left"|"right"|"quad"|"qquad"=>return Some(None),
        _=>return None,
    };
    Some(Some(atom))
}
fn latex_atoms(s:&str)->Option<Vec<(char,usize,usize)>>{
    let mut it=s.char_indices().peekable();
    let mut out=Vec::new();
    while let Some((start,c))=it.next(){
        if c=='\\'{
            let (next,b)=it.next()?;
            let mut end=next+b.len_utf8();
            if b.is_ascii_alphabetic(){
                while let Some(&(i,k))=it.peek(){
                    if !k.is_ascii_alphabetic(){break;}
                    end=i+k.len_utf8();it.next();
                }
                if let Some(atom)=command(&s[next..end])?{out.push((atom,start,end));}
            } else if b=='%' || b=='|'{
                out.push((b,start,end));
            } else if !",;: !".contains(b){return None;}
        } else if !c.is_whitespace() && !"{}~^_".contains(c){
            out.push((glyph_char(c)?,start,start+c.len_utf8()));
        }
    }
    Some(out)
}
pub(crate) fn compare(layer:Option<&str>,pred:Option<&str>)->Value{
    let Some(raw)=pred.filter(|s|!s.trim().is_empty()) else {
        return json!({"status":"no_prediction","warning":false,"reason":"Chưa có dự đoán +M."});
    };
    let Some(layer)=layer else {
        return json!({"status":"unchecked","warning":false,"reason":"Chưa kiểm chéo: thiếu ánh xạ hoặc không xác định được đủ glyph."});
    };
    let parsing=layer.chars().filter(|c|!c.is_whitespace()&&!"√⃗".contains(*c)).map(glyph_char)
        .collect::<Option<Vec<_>>>().zip(latex_atoms(raw));
    let Some((chars,atoms))=parsing.filter(|(chars,atoms)|!chars.is_empty()&&!atoms.is_empty()) else {
        return json!({"status":"unchecked","warning":false,"reason":"Chưa kiểm chéo: có ký hiệu hoặc lệnh LaTeX chưa hỗ trợ."});
    };
    let mut needed=BTreeMap::new();
    for c in chars{*needed.entry(c).or_insert(0usize)+=1;}
    let mut extra_counts=BTreeMap::new();
    for &(c,_,_) in &atoms{
        let count=needed.entry(c).or_default();
        if *count>0{*count-=1;}
        else{*extra_counts.entry(c).or_insert(0usize)+=1;}
    }
    let extra:Vec<_>=extra_counts.iter().map(|(c,n)|json!({"char":c,"count":n})).collect();
    // If identical tokens repeat, every occurrence is a possible mismatch.
    let spans:Vec<_>=atoms.into_iter().filter(|(c,_,_)|extra_counts.contains_key(c)).map(|(c,start,end)|
        json!({"char":c,"start":raw[..start].encode_utf16().count(),"end":raw[..end].encode_utf16().count()})).collect();
    let missing:String=needed.into_iter().flat_map(|(c,n)|std::iter::repeat_n(c,n)).collect();
    let warn=!extra.is_empty()||!missing.is_empty();
    json!({"status":if warn{"mismatch"}else{"characters_match"},"warning":warn,
        "extra":extra,"spans":spans,"missing":missing,
        "reason":if warn{"Ký tự +M lệch lớp chữ PDF. Đối chiếu ảnh trước khi duyệt."}
          else{"Tập ký tự khớp; chưa xác nhận thứ tự hay cấu trúc toán."}})
}

fn structure_key(raw:&str)->String{

    // Only a wrapper around one complete simple fraction at the end of an
    // expression is redundant here. Never strip a group used as a script,
    // command argument, scope for a style, or group with a trailing script.
    let key: String=raw.replace("\\dfrac","\\frac").replace("\\tfrac","\\frac")
        .chars().filter(|c|!c.is_whitespace()&&*c!='~').collect();
    fn wrapped_numeric_fraction(s:&str)->Option<&str>{
        let body=s.strip_prefix('{')?.strip_suffix('}')?;
        let (numerator,denominator)=body.strip_prefix("\\frac{")?.strip_suffix('}')?.split_once("}{")?;
        if [numerator,denominator].iter().all(|s|!s.is_empty()&&s.bytes().all(|b|b.is_ascii_digit())){
            Some(body)
        }else{None}
    }
    if let Some(open)=key.find('{'){
        let (prefix,rest)=key.split_at(open);
        let number=prefix.strip_prefix('-').or_else(||prefix.strip_prefix('+')).unwrap_or(prefix);
        if number.bytes().all(|b|b.is_ascii_digit()){
            if let Some(body)=wrapped_numeric_fraction(rest){return format!("{prefix}{body}");}
        }
    }
    key
}
fn use_structure(check:&mut Value,rebuilt:Option<&str>,raw:Option<&str>)->&'static str{
    match (rebuilt,raw.filter(|s|!s.trim().is_empty())){
        (Some(a),Some(b)) if check["status"]=="characters_match" && structure_key(a)==structure_key(b)=>{
            check["status"]=json!("structures_match");
            check["reason"]=json!("Kết quả dựng từ glyph và +M khớp cấu trúc được hỗ trợ. Hãy so ảnh.");
            "both_agree"
        }
        (Some(_),Some(_))=>{
            check["status"]=json!("structure_mismatch");
            check["reason"]=json!("Công thức dựng từ lớp chữ khác +M. Kết quả +M không bị sửa; hãy so hai bản với ảnh.");
            check["warning"]=json!(true);
            "plusm_disagrees"
        }
        (Some(_),None)=>{
            check["status"]=json!("reconstructed");
            check["reason"]=json!("Dựng từ vị trí glyph PDF; chưa có +M để kiểm chéo. Hãy so ảnh.");
            "reconstructed"
        }
        (None,Some(_))=>"plusm",
        _=>"none",
    }
}
fn review_state(check:&Value, complete:bool, fragment:bool)->&'static str{
    if fragment{return "image_required";}
    match check["status"].as_str(){
        Some("structures_match") if complete=>"confirmed",
        Some("mismatch"|"structure_mismatch")=>"different",
        _=>"image_required",
    }
}
fn json_at(p:&Path, cap:u64)->Result<Value>{Ok(serde_json::from_slice(&crate::read_bounded(p,cap)?)?)}
fn write_json(path:&Path,value:&Value)->Result<()>{
    let mut f=OpenOptions::new().write(true).create_new(true).open(path)?;
    serde_json::to_writer_pretty(&mut f,value)?;f.write_all(b"\n")?;f.sync_all()?;
    Ok(())
}
pub(crate) fn run(input:&Path,pred:&Path,out:&Path)->Result<()>{
    let layout=json_at(&input.join("layout.json"),32<<20)?;
    let model=json_at(pred,16<<20)?;
    if model["budget_ok"]!=true{return Err("Kết quả +M không hoàn tất hoặc vượt ngân sách.".into());}
    let preds=model["predictions"].as_object().ok_or("Thiếu dự đoán +M.")?;
    let hashes=model["crop_sha256"].as_object().ok_or("Kết quả +M thiếu mã SHA-256 ảnh.")?;
    if preds.keys().ne(hashes.keys()){return Err("Dự đoán và mã SHA-256 ảnh không khớp.".into());}
    let mut used=0;
    if preds.len()>200{return Err("Quá nhiều dự đoán công thức.".into());}
    let mut review=json_at(&input.join("formula-review-data.json"),48<<20)?;
    if layout["source_sha256"]!=review["source_sha256"] || !layout["source_sha256"].is_string(){
        return Err("Màn soát và PDF không cùng nguồn.".into());
    }
    let rows=review["rows"].as_array_mut().ok_or("Thiếu hàng màn soát.")?;
    let pages=layout["pages"].as_array().ok_or("Thiếu trang độ phân giải lớp chữ.")?;
    let mut checks=BTreeMap::new();
    for page in pages{
        for r in page["regions"].as_array().ok_or("Thiếu vùng lớp chữ.")?{
            if r["type"]!="formula"{continue;}
            let id=r["id"].as_str().ok_or("Thiếu mã vùng công thức.")?;
            let image=r["image"].as_str().and_then(|s|s.strip_prefix("crops/")).and_then(|s|s.strip_suffix(".png"))
                .ok_or("Thiếu mã ảnh vùng công thức.")?;
            let raw=preds.get(image).map(|p|{
                if !r["crop_sha256"].is_string()||hashes.get(image)!=Some(&r["crop_sha256"]){
                    return Err("Ảnh của dự đoán +M không khớp vùng PDF.");
                }
                used+=1;
                p.as_str().filter(|s|s.len()<=16384).ok_or("Dự đoán công thức sai kiểu hoặc quá dài.")
            }).transpose()?;
            let layer=r["formula_layer"].as_str();
            let mut check=compare(layer,raw);
            check["raw_plusm"]=json!(raw);
            check["pdf_characters"]=json!(layer);
            let rebuilt=r["formula_rebuilt"].as_str();
            check["reconstructed"]=json!(rebuilt);
            let selected_source=use_structure(&mut check,rebuilt,raw);
            check["result_source"]=json!(selected_source);
            let advisory=r["formula_geometry_advisory"]==true;
            let complete=r["missing_glyphs"].as_u64()==Some(0) && layer.is_some() && rebuilt.is_some() && !advisory;
            if advisory && check["status"]=="structures_match"{
                check["reason"]=json!("Vị trí mũ gợi ý phạm vi nhưng không đủ xác nhận. Phải so ảnh trước khi duyệt.");
                check["result_source"]=json!("plusm_advisory_scope");
            }
            let fragment=r["formula_fragment"].as_bool().unwrap_or(false);
            let state=review_state(&check,complete,fragment);
            check["review_state"]=json!(state);
            if fragment {
                check["reason"]=json!("Vùng công thức có thể bị tách. Phải so với ảnh trước khi duyệt.");
            }
            let row=rows.iter_mut().find(|row|row["id"]==id && row["kind"]=="formula").ok_or("Thiếu hàng công thức cần soát.")?;
            row["raw"]=json!(raw.filter(|s|!s.trim().is_empty()));
            row["formulaCheck"]=check.clone();
            if checks.insert(id,check).is_some(){return Err("Trùng mã công thức.".into());}
        }
    }
    if used!=preds.len(){return Err("Có dự đoán +M không thuộc tài liệu này.".into());}
    fs::create_dir(out)?;
    write_json(&out.join("formula-checks.json"),&json!({"source_sha256":layout["source_sha256"],"checks":checks}))?;
    crate::write_review_page(&out.join("review.html"),review)
}

#[cfg(test)]
mod tests{
    use super::*;
    #[test]fn extra_and_multiplicity(){
        let q=compare(Some("821"),Some(r"1\mathrm{~\frac{8}{21}~}"));
        assert_eq!(q["warning"],true);
        assert_eq!(q["extra"][0]["char"],"1");
        assert_eq!(q["spans"].as_array().map(Vec::len),Some(2));
        assert_eq!(compare(Some("225"),Some(r"2\frac{2}{5}"))["warning"],false);
        assert_eq!(compare(Some("225"),Some(r"\frac{2}{5}"))["missing"],"2");
    }

    #[test]fn terminal_numeric_fraction_wrapper_only(){
        let rules=[
            (r"2{\frac{1}{67}}",r"2\frac{1}{67}"),
            (r"-{\frac{2}{3}}",r"-\frac{2}{3}"),
            (r"0{\frac{103}{109}}",r"0\frac{103}{109}"),
        ];
        for (wrapped,bare) in rules {assert_eq!(structure_key(wrapped),structure_key(bare));}
        let controls=[
            (r"(\frac{2}{3})^4",r"\frac{2^4}{3}"),
            (r"\frac{2^4}{3}",r"\frac{2}{3^4}"),
            (r"x^{2{\frac{1}{3}}}",r"x^2\frac{1}{3}"),
            (r"2{\frac{1}{3}}^4",r"(2\frac{1}{3})^4"),
            (r"-{\frac{2}{3}}",r"+\frac{2}{3}"),
            (r"\frac{2}{3{\pm}4}",r"\frac{2}{3+4}"),
            (r"\frac{2,5}{3}",r"\frac{2.5}{3}"),
            (r"\frac{\mathbf{2}}{3}",r"\frac{2}{3}"),
            (r"\mathbf{v}",r"v"),
            (r"2{\frac{1}{3}}",r"\frac{1}{3}"),
            (r"\frac{1}{3}",r"\frac{3}{1}"),
            (r"{\mathrm{\frac{2}{3}}}",r"\frac{2}{3}"),
            (r"-{\frac{2}{3}}",r"\frac{-2}{3}"),
        ];
        for (a,b) in controls {assert_ne!(structure_key(a),structure_key(b),"{a} vs {b}");}
    }
    #[test]fn structural_difference_is_not_repaired(){
        let mut q=compare(Some("12"),Some(r"\frac{2}{1}"));
        assert!(!q["warning"].as_bool().unwrap());
        assert_eq!(use_structure(&mut q,Some(r"\frac{1}{2}"),Some(r"\frac{2}{1}")),"plusm_disagrees");
        assert_eq!(q["warning"],true);
    }
    #[test]fn only_complete_structural_agreement_is_confirmed(){
        assert_eq!(review_state(&json!({"status":"structures_match"}),true,false),"confirmed");
        for status in ["characters_match","unchecked","reconstructed","plusm","no_prediction","unmatched_fragment"] {
            assert_eq!(review_state(&json!({"status":status}),true,false),"image_required");
        }
        assert_eq!(review_state(&json!({"status":"structures_match"}),false,false),"image_required");
        assert_eq!(review_state(&json!({"status":"structures_match"}),true,true),"image_required");
        for status in ["mismatch","structure_mismatch"] {
            assert_eq!(review_state(&json!({"status":status}),true,false),"different");
        }
        let mut q=compare(Some("25967"),Some(r"\frac{59^{2}}{67}"));
        assert_eq!(review_state(&q,true,false),"image_required");
        use_structure(&mut q,Some(r"(\frac{59}{67})^{2}"),Some(r"\frac{59^{2}}{67}"));
        assert_eq!(review_state(&q,true,false),"different");
    }
    #[test]fn unmatched_and_greek(){
        assert_eq!(compare(None,Some("1"))["status"],"unchecked");
        assert_eq!(compare(Some("α−2"),Some(r"\alpha-2"))["status"],"characters_match");
        assert_eq!(compare(Some("12"),Some(r"\unknown{12}"))["status"],"unchecked");
    }
}
