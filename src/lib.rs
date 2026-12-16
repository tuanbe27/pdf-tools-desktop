use anyhow::{anyhow, bail, ensure, Context, Result};
use image::{DynamicImage, ImageEncoder, ImageFormat, ImageReader};
use lopdf::{dictionary, Dictionary, Document, Object, ObjectId, Stream};
use std::{
    fs::{self, OpenOptions}, io::{Cursor, Read, Write}, path::Path,
};

pub const INPUT_LIMIT: u64 = 48 * 1024 * 1024;
pub const PAGE_LIMIT: usize = 240;
pub const IMAGE_BATCH_LIMIT: usize = 40;
const OUTPUT_LIMIT: usize = 128 * 1024 * 1024;
const INPUT_BATCH_LIMIT: u64 = 96 * 1024 * 1024;

fn validate_file(path: &Path) -> Result<u64> {
    let meta = fs::metadata(path).context("Không mở được tệp")?;
    ensure!(meta.is_file(), "Hãy chọn một tệp");
    ensure!(meta.len() <= INPUT_LIMIT, "Mỗi tệp tối đa 48 MiB");
    Ok(meta.len())
}
fn read_file(path: &Path) -> Result<Vec<u8>> {
    validate_file(path)?;
    let mut data = Vec::new();
    fs::File::open(path)?.take(INPUT_LIMIT + 1).read_to_end(&mut data)?;
    ensure!(data.len() as u64 <= INPUT_LIMIT, "Mỗi tệp tối đa 48 MiB");
    Ok(data)
}
pub fn save_new(path: &Path, data: &[u8]) -> Result<()> {
    ensure!(data.len() <= OUTPUT_LIMIT, "Kết quả vượt quá 128 MiB");
    let mut file = OpenOptions::new().write(true).create_new(true).open(path)
        .context("Không thể tạo tệp mới; hãy chọn tên chưa có")?;
    if let Err(err) = file.write_all(data).and_then(|()| file.sync_all()) {
        drop(file);
        let _ = fs::remove_file(path);
        return Err(err.into());
    }
    Ok(())
}
fn read_pdf(path: &Path) -> Result<Document> {
    let data = read_file(path)?;
    let doc = Document::load_mem(&data).context("Không đọc được PDF; tệp có thể bị khóa hoặc hỏng")?;
    ensure!(!doc.trailer.has(b"Encrypt") && !doc.is_encrypted() && doc.encryption_state.is_none(), "Không hỗ trợ PDF được mã hóa");
    Ok(doc)
}
pub fn count_pdf(path: &Path) -> Result<usize> {
    let count = read_pdf(path)?.get_pages().len();
    ensure!(count > 0 && count <= PAGE_LIMIT, "PDF cần có từ 1 đến 240 trang");
    Ok(count)
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct PageSelection {
    pub number: u32,
    pub turns: u8,
}
impl PageSelection {
    pub fn parse(value: &str) -> Result<Vec<Self>> {
        let mut out = Vec::new();
        for segment in value.split(',') {
            let (page, turns) = segment.split_once(':').unwrap_or((segment, "0"));
            let number = page.trim().parse::<u32>().context("Số trang không hợp lệ")?;
            let turns = turns.trim().parse::<u8>().context("Góc xoay không hợp lệ")?;
            ensure!(number >= 1 && turns <= 3, "Trang tính từ 1; chiều xoay từ 0 đến 3");
            out.push(Self { number, turns });
            ensure!(out.len() <= PAGE_LIMIT, "Kết quả tối đa 240 trang");
        }
        Ok(out)
    }
}
pub struct PdfInput<'a> {
    pub path: &'a Path,
    /// None copies all pages in their current order.
    pub pages: Option<Vec<PageSelection>>,
}
fn inherited(doc: &Document, page: ObjectId, key: &[u8]) -> Option<Object> {
    let mut id = page;
    for _ in 0..128 {
        let dict = doc.get_dictionary(id).ok()?;
        if let Ok(value) = dict.get(key) { return Some(value.clone()); }
        id = dict.get(b"Parent").ok()?.as_reference().ok()?;
    }
    None
}
fn contains_signature(doc: &Document) -> bool {
    fn sig(d: &Dictionary) -> bool {
        let named = |key: &[u8]| d.get(key).and_then(Object::as_name).ok();
        named(b"FT") == Some(b"Sig") || matches!(named(b"Type"), Some(b"Sig" | b"DocTimeStamp"))
            || d.has(b"ByteRange") || d.has(b"Perms")
    }
    fn visit(o: &Object, depth: usize) -> bool {
        if depth > 128 { return true; }
        match o {
            Object::Dictionary(d) => sig(d) || d.iter().any(|(_,v)| visit(v,depth+1)),
            Object::Array(arr) => arr.iter().any(|v|visit(v,depth+1)),
            Object::Stream(s) => sig(&s.dict),
            _ => false,
        }
    }
    doc.objects.values().any(|o| visit(o,0))
}
/// Rebuild the page tree from selected source pages without rasterizing content.
pub fn edit_pdf(inputs: &[PdfInput<'_>], output: &Path) -> Result<()> {
    ensure!(!inputs.is_empty() && inputs.len() <= IMAGE_BATCH_LIMIT, "Chọn từ 1 đến 40 PDF");
    let mut bytes = 0;
    let mut doc = Document::with_version("1.7");
    let pages_id = doc.new_object_id();
    let root_id = doc.new_object_id();
    let mut kids = Vec::new();
    for input in inputs {
        bytes += validate_file(input.path)?;
        ensure!(bytes <= INPUT_BATCH_LIMIT, "Tổng các tệp tối đa 96 MiB");
        let mut src = read_pdf(input.path)?;
        ensure!(!contains_signature(&src), "Không tạo bản đã chỉnh từ PDF có chữ ký số");
        src.renumber_objects_with(doc.max_id + 1);
        let pages = src.get_pages();
        ensure!(!pages.is_empty() && pages.len() <= PAGE_LIMIT, "Mỗi PDF cần có từ 1 đến 240 trang");
        let take = input.pages.clone().unwrap_or_else(|| pages.keys().map(|number| PageSelection { number: *number, turns: 0 }).collect());
        ensure!(kids.len() + take.len() <= PAGE_LIMIT, "Kết quả tối đa 240 trang");
        let mut copies = Vec::new();
        for p in take {
            let id = *pages.get(&p.number).ok_or_else(|| anyhow!("Không có trang {}", p.number))?;
            let mut page = src.get_dictionary(id)?.clone();
            for key in [&b"Resources"[..], b"MediaBox", b"CropBox", b"Rotate"] {
                if let Some(value) = inherited(&src, id, key) { page.set(key, value); }
            }
            let old_rotation = page.get(b"Rotate").and_then(|v| src.dereference(v)).and_then(|(_, v)| v.as_i64()).unwrap_or(0);
            page.set("Rotate", (old_rotation + i64::from(p.turns) * 90).rem_euclid(360));
            page.set("Parent", pages_id);
            for key in [&b"Annots"[..], b"AA", b"Metadata", b"StructParents", b"PieceInfo", b"Thumb"] {
                page.remove(key);
            }
            copies.push(page);
        }
        doc.max_id = src.max_id.max(doc.max_id);
        doc.objects.append(&mut src.objects);
        for page in copies {
            let id = doc.add_object(page);
            kids.push(Object::Reference(id));
        }
    }
    ensure!(!kids.is_empty(), "Cần giữ lại ít nhất một trang");
    doc.objects.insert(pages_id, Object::Dictionary(dictionary! {
        "Type" => "Pages",
        "Count" => kids.len() as i64,
        "Kids" => kids,
    }));
    doc.objects.insert(root_id, Object::Dictionary(dictionary! { "Type" => "Catalog", "Pages" => pages_id }));
    doc.trailer.set("Root", root_id);
    doc.prune_objects();
    let mut encoded = Vec::new();
    doc.save_to(&mut encoded)?;
    save_new(output, &encoded)
}
fn load_photo(path: &Path) -> Result<DynamicImage> {
    let data = read_file(path)?;
    let mut reader = ImageReader::new(Cursor::new(data)).with_guessed_format()?;
    ensure!(matches!(reader.format(), Some(ImageFormat::Png | ImageFormat::Jpeg)), "Chỉ hỗ trợ JPG/PNG");
    let mut limits = image::Limits::default();
    limits.max_image_width = Some(6500);
    limits.max_image_height = Some(6500);
    limits.max_alloc = Some(192 * 1024 * 1024);
    reader.limits(limits);
    Ok(reader.decode().context("Không đọc được ảnh hoặc ảnh quá lớn")?)
}
pub fn photos_to_pdf(inputs: &[impl AsRef<Path>], output: &Path) -> Result<()> {
    ensure!(!inputs.is_empty() && inputs.len() <= IMAGE_BATCH_LIMIT, "Chọn từ 1 đến 40 ảnh");
    let mut bytes = 0;
    let mut doc = Document::with_version("1.5");
    let pages_id = doc.new_object_id();
    let mut kids = Vec::new();
    for input in inputs {
        let path = input.as_ref();
        bytes += validate_file(path)?;
        ensure!(bytes <= INPUT_BATCH_LIMIT, "Tổng ảnh tối đa 96 MiB");
        let rgba = load_photo(path)?.into_rgba8();
        let (w, h) = rgba.dimensions();
        let rgb = image::ImageBuffer::from_fn(w, h, |x, y| {
            let [r,g,b,a] = rgba.get_pixel(x,y).0;
            let blend = |v: u8| ((u32::from(v)*u32::from(a)+255*(255-u32::from(a))+127)/255) as u8;
            image::Rgb([blend(r),blend(g),blend(b)])
        });
        let mut jpeg = Vec::new();
        image::codecs::jpeg::JpegEncoder::new_with_quality(&mut jpeg, 94)
            .write_image(&rgb, w, h, image::ExtendedColorType::Rgb8)?;
        let image_id = doc.add_object(Stream::new(dictionary! {
            "Type" => "XObject", "Subtype" => "Image", "Width" => i64::from(w),
            "Height" => i64::from(h), "ColorSpace" => "DeviceRGB",
            "BitsPerComponent" => 8, "Filter" => "DCTDecode",
        }, jpeg));
        let (pw, ph): (f32, f32) = if w > h { (841.89, 595.28) } else { (595.28, 841.89) };
        let scale = ((pw-32.0)/(w as f32)).min((ph-32.0)/(h as f32));
        let (aw, ah) = (w as f32 * scale, h as f32 * scale);
        let content = format!("q\n{aw:.3} 0 0 {ah:.3} {:.3} {:.3} cm\n/Photo Do\nQ\n", (pw-aw)/2.0, (ph-ah)/2.0);
        let stream = doc.add_object(Stream::new(Dictionary::new(), content.into_bytes()));
        let resources = dictionary! { "XObject" => dictionary! { "Photo" => image_id } };
        let page = doc.add_object(dictionary! {
            "Type" => "Page", "Parent" => pages_id,
            "MediaBox" => vec![0.into(), 0.into(), pw.into(), ph.into()],
            "Contents" => stream, "Resources" => resources,
        });
        kids.push(Object::Reference(page));
    }
    doc.objects.insert(pages_id, Object::Dictionary(dictionary! {
        "Type" => "Pages", "Count" => kids.len() as i64, "Kids" => kids,
    }));
    let root = doc.add_object(dictionary! { "Type" => "Catalog", "Pages" => pages_id });
    doc.trailer.set("Root", root);
    let mut encoded = Vec::new();
    doc.save_to(&mut encoded)?;
    save_new(output, &encoded)
}

pub fn render_page(path: &Path, page_no: u32, edge: u32, jpeg: bool, output: &Path) -> Result<()> {
    render_page_rotated(path, page_no, edge, jpeg, 0, output)
}
fn render_page_rotated(path: &Path, page_no: u32, edge: u32, jpeg: bool, turns: u8, output: &Path) -> Result<()> {
    ensure!(turns <= 3, "Góc xoay không hợp lệ");
    let raw = render_bytes(path,page_no,edge)?;
    let mut reader = ImageReader::with_format(Cursor::new(raw), ImageFormat::Png);
    let mut limits = image::Limits::default();
    limits.max_image_width = Some(8192);
    limits.max_image_height = Some(8192);
    limits.max_alloc = Some(192 * 1024 * 1024);
    reader.limits(limits);
    let img = reader.decode().context("Không đọc được ảnh do Windows xuất")?;
    // Native rendering can scale according to Windows DPI; enforce API dimensions from actual pixels.
    let img = if img.width().max(img.height()) != edge {
        img.resize(edge, edge, image::imageops::FilterType::Triangle)
    } else { img };
    let img = match turns {1=>img.rotate90(),2=>img.rotate180(),3=>img.rotate270(),_=>img};
    let mut bytes = Cursor::new(Vec::new());
    if jpeg {
        let rgb = img.into_rgb8();
        image::codecs::jpeg::JpegEncoder::new_with_quality(&mut bytes, 94).write_image(
            &rgb, rgb.width(), rgb.height(), image::ExtendedColorType::Rgb8)?;
    } else {
        img.write_to(&mut bytes, ImageFormat::Png)?;
    }
    save_new(output,&bytes.into_inner())
}
fn render_bytes(path: &Path, page_no: u32, edge: u32) -> Result<Vec<u8>> {
    use windows::{
        core::HSTRING, Data::Pdf::{PdfDocument, PdfPageRenderOptions},
        Graphics::Imaging::BitmapEncoder, Storage::{StorageFile, Streams::{DataReader, InMemoryRandomAccessStream}},
        Win32::System::WinRT::{RoInitialize, RoUninitialize, RO_INIT_MULTITHREADED},
    };
    ensure!((128..=3500).contains(&edge), "Kích cỡ ảnh ngoài giới hạn");
    ensure!(page_no >= 1 && page_no <= PAGE_LIMIT as u32, "Số trang ngoài giới hạn");
    validate_file(path)?;
    // Only called in a worker process (and never on the UI message thread).
    unsafe { RoInitialize(RO_INIT_MULTITHREADED)?; }
    struct Com;
    impl Drop for Com { fn drop(&mut self) { unsafe { RoUninitialize(); } } }
    let _com = Com;
    let path = std::path::absolute(path)?;
    let file = StorageFile::GetFileFromPathAsync(&HSTRING::from(path.to_string_lossy().as_ref()))?.get()?;
    let doc = PdfDocument::LoadFromFileAsync(&file)?.get().context("Windows không mở được PDF; tệp có thể bị khóa hoặc hỏng")?;
    ensure!(!doc.IsPasswordProtected()?, "Không hỗ trợ PDF khóa mật khẩu");
    ensure!(page_no <= doc.PageCount()?, "Không có trang này");
    let page = doc.GetPage(page_no - 1)?;
    let size = page.Size()?;
    ensure!(size.Width.is_finite() && size.Height.is_finite() && size.Width > 0.0 && size.Height > 0.0, "Kích thước trang không hợp lệ");
    let scale = edge as f32 / size.Width.max(size.Height);
    let options = PdfPageRenderOptions::new()?;
    options.SetDestinationWidth((size.Width*scale).round().max(1.0) as u32)?;
    options.SetDestinationHeight((size.Height*scale).round().max(1.0) as u32)?;
    options.SetBitmapEncoderId(BitmapEncoder::PngEncoderId()?)?;
    let stream = InMemoryRandomAccessStream::new()?;
    page.RenderWithOptionsToStreamAsync(&stream, &options)?.get()?;
    let length = stream.Size()?;
    ensure!(length > 0 && length <= OUTPUT_LIMIT as u64, "Ảnh xuất vượt giới hạn");
    let input = stream.GetInputStreamAt(0)?;
    let reader = DataReader::CreateDataReader(&input)?;
    let n = reader.LoadAsync(length as u32)?.get()?;
    ensure!(u64::from(n) == length, "Ảnh xuất không đầy đủ");
    let mut bytes = vec![0; n as usize];
    reader.ReadBytes(&mut bytes)?;
    Ok(bytes)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn selection_parses_and_rejects_invalid_values() {
        assert_eq!(PageSelection::parse("2:1,1").unwrap(), [
            PageSelection { number: 2, turns: 1 }, PageSelection { number: 1, turns: 0 },
        ]);
        for value in ["0", "", "a", "1:4", "1,"] { assert!(PageSelection::parse(value).is_err(), "{value}"); }
    }
}

pub fn jobs(args: Vec<std::ffi::OsString>) -> Result<String> {
    fn word(args: &[std::ffi::OsString], i: usize) -> Result<&str> {
        args.get(i).and_then(|v| v.to_str()).ok_or_else(|| anyhow!("Thiếu tham số hoặc tham số không hợp lệ"))
    }
    fn path(args: &[std::ffi::OsString], i: usize) -> Result<&Path> {
        args.get(i).map(Path::new).ok_or_else(|| anyhow!("Thiếu đường dẫn"))
    }
    let cmd = word(&args, 0).unwrap_or("help");
    match cmd {
        "count" => { ensure!(args.len()==2,"count INPUT"); Ok(count_pdf(path(&args,1)?)?.to_string()) },
        "render" | "render-rotated" => {
            let (input, output)=(path(&args,1)?,path(&args,2)?);
            let page=word(&args,3)?.parse()?;
            let edge=word(&args,4)?.parse()?;
            let jpeg=match word(&args,5)? {"jpg"|"jpeg"=>true,"png"=>false,_=>bail!("Ảnh xuất phải là PNG hoặc JPG")};
            let wanted_ext=output.extension().and_then(|s| s.to_str()).unwrap_or("").to_ascii_lowercase();
            ensure!(if jpeg {matches!(wanted_ext.as_str(),"jpg"|"jpeg")}else{wanted_ext=="png"},"Đuôi tệp không khớp định dạng ảnh");
            if cmd=="render-rotated" {
                let turns=word(&args,6)?.parse::<u8>()?;
                ensure!(turns<=3,"Góc xoay không hợp lệ");
                render_page_rotated(input,page,edge,jpeg,turns,output)?;
            } else {render_page(input,page,edge,jpeg,output)?;}
            Ok(String::new())
        },
        "edit" => {
            ensure!(args.len()==4,"edit INPUT OUTPUT PAGES");
            edit_pdf(&[PdfInput{path:path(&args,1)?,pages:Some(PageSelection::parse(word(&args,3)?)?)}],path(&args,2)?)?;
            Ok(String::new())
        },
        "merge" => {
            ensure!(args.len()>=3,"merge OUTPUT INPUT ...");
            let inputs=args[2..].iter().map(|p|PdfInput{path:Path::new(p),pages:None}).collect::<Vec<_>>();
            edit_pdf(&inputs,path(&args,1)?)?;
            Ok(String::new())
        },
        "photos" => {
            ensure!(args.len()>=3,"photos OUTPUT INPUT ...");
            let inputs=args[2..].iter().map(Path::new).collect::<Vec<_>>();
            photos_to_pdf(&inputs,path(&args,1)?)?;
            Ok(String::new())
        },
        "help" | "--help" | "-h" => Ok("Gọn PDF\n  count INPUT.pdf\n  render INPUT.pdf OUTPUT.png PAGE LONG_EDGE png|jpg\n  edit INPUT.pdf OUTPUT.pdf 3:1,1 (trang:góc xoay 90°)\n  photos OUTPUT.pdf IMAGE.png ...\n  merge OUTPUT.pdf INPUT.pdf ...".into()),
        _ => bail!("Tác vụ không được hỗ trợ"),
    }
}
