//! Stage 4 route selection. Inference is only text OCR, and only for missing/bad text.
use crate::{pdf_raster::{self, Renderer}, pdf_text::{self, Line, Page}, Result};
use base64::{engine::general_purpose::STANDARD, Engine};
use serde_json::json;
use sha2::{Digest, Sha256};
use std::{collections::BTreeMap, fs, io::Write, path::Path, time::Instant};
pub type Rect=[f64;4];
const FORMULA_FONT:&str="Vùng có font ký hiệu toán; cần so ảnh công thức.";
const FORMULA_UNMAPPED:&str="Thiếu ánh xạ trong công thức; so ảnh gốc hoặc chạy nhận dạng +M tùy chọn.";
const FORMULA_FRACTION:&str="Vạch phân số có glyph toán trên và dưới; giữ cả biểu thức trong một vùng.";
const FORMULA_SYMBOL:&str="Vùng có mật độ ký hiệu toán cao; cần so ảnh công thức.";
const IMAGE:&str="Ảnh XObject trong PDF; không chạy OCR chữ trên hình minh họa.";
const FROM_SCAN:&str="Không có lớp chữ dùng được; OCR toàn trang offline.";
const JOB_LIMIT:usize=120;
const RASTER_LIMIT:usize=32<<20;
#[derive(Clone,Debug)]
struct Region {
    id:String,
    kind:&'static str,
    source:&'static str,
    routing_reason:&'static str,
    bbox_pt:Rect,
    text:Option<String>,
    image:Option<String>,
    crop_bbox_pt:Option<Rect>,
    good_glyphs:usize,
    missing_glyphs:usize,
}
impl Region {
    fn new(kind:&'static str,source:&'static str,reason:&'static str,bbox_pt:Rect,text:Option<String>)->Self{
        Self{id:String::new(),kind,source,routing_reason:reason,bbox_pt,text,image:None,crop_bbox_pt:None,good_glyphs:0,missing_glyphs:0}
    }
    fn json(&self)->serde_json::Value{
        let mut row=json!({"id":self.id,"type":self.kind,"source":self.source,
            "routing_reason":self.routing_reason,"bbox_pt":self.bbox_pt,
            "good_glyphs":self.good_glyphs,"missing_glyphs":self.missing_glyphs});
        if let Some(text)=&self.text{row["text"]=json!(text);}
        if let Some(image)=&self.image{row["image"]=json!(image);}
        if let Some(b)=self.crop_bbox_pt{row["crop_bbox_pt"]=json!(b);}
        row
    }
    fn needs_raster(&self)->bool {matches!(self.source,"ocr-text"|"formula-candidate"|"symbol-review")}
}
fn union(a:Rect,b:Rect)->Rect{[a[0].min(b[0]),a[1].min(b[1]),a[2].max(b[2]),a[3].max(b[3])]}
fn page_bounds(p:&Page)->Rect{[0.,0.,p.width_pt,p.height_pt]}
fn formula_crop(box_pt:Rect,page:Rect,prose:&[Rect])->Rect{
    let mut result=expanded(box_pt,page,8.);
    for t in prose{
        // Use native prose geometry only. Keep every pixel inside the formula
        // box (including a real leading coefficient), regardless of neighbors.
        if t[3]<=box_pt[1] || t[1]>=box_pt[3]{continue;}
        if t[2]<=box_pt[0] && t[2]>result[0]{
            result[0]=result[0].max((t[2]+0.5).max(box_pt[0]-2.).min(box_pt[0]));
        }
        if t[0]>=box_pt[2] && t[0]<result[2]{
            result[2]=result[2].min((t[0]-0.5).min(box_pt[2]+2.).max(box_pt[2]));
        }
    }
    result
}

fn expanded(r:Rect,p:Rect,pad:f64)->Rect{
    [(r[0]-pad).max(0.),(r[1]-pad).max(0.),(r[2]+pad).min(p[2]),(r[3]+pad).min(p[3])]
}
#[cfg(test)]
use pdf_text::math_name as math_font;
fn density(text:&str)->bool {
    let mut ops=0usize;
    let mut strong=false;
    let mut n=0usize;
    for c in text.chars().filter(|c|!c.is_whitespace()) {
        n+=1;
        let hard="=√∫∑∏±×÷≤≥≠≈∂∇∞".contains(c);
        strong|=hard;
        if hard||"+−*/^_²³⁴".contains(c) {ops+=1;}
    }
    strong&&ops>=2&&ops*5>=n
}
fn valid(route:pdf_text::TextRoute)->bool {
    matches!(route.source(),"text-layer"|"text-layer-converted")
}
fn append_line(result:&mut Vec<Region>,l:&Line,bars:&[Rect],formula_check:bool){
    use pdf_text::TextRoute::*;
    if l.route==Suspicious {
        result.push(Region::new("text","ocr-text",l.route.reason(),l.bbox_pt,None));
        return;
    }
    let glyphs=l.words.iter().flat_map(|w|&w.glyphs);
    let mut math_glyphs=0;
    let mut prose_glyphs=0;
    for g in glyphs.clone() {if g.math{math_glyphs+=1;}else if g.text.chars().any(char::is_alphabetic){prose_glyphs+=1;}}
    let near_rule=bars.iter().any(|b| {
        l.bbox_pt[0]<=b[2]+4. && l.bbox_pt[2]>=b[0]-4.
            && l.bbox_pt[1]<=b[3]+16. && l.bbox_pt[3]>=b[1]-16.
    });
    let inline_variable=math_glyphs>0&&math_glyphs<=2&&prose_glyphs>=6&&!near_rule;
    // Keep the legacy plain route intact. Formula review needs the actual math crop.
    if !formula_check && inline_variable && glyphs.clone().all(|g|valid(g.route)) && !density(&l.text) {
        let mut r=Region::new("text",l.route.source(),l.route.reason(),l.bbox_pt,Some(l.text.clone()));
        r.good_glyphs=glyphs.count();
        result.push(r);return;
    }
    if glyphs.clone().all(|g|valid(g.route)) && density(&l.text) {
        let mut r=Region::new("formula","formula-candidate",FORMULA_SYMBOL,l.bbox_pt,None);
        r.good_glyphs=glyphs.count();result.push(r);
        return;
    }
    let mut active:Option<Region>=None;
    for w in &l.words {
        // On mixed text only OCR uncertain runs when a majority of this word is missing.
        // Never place a good glyph inside such a run; private-use symbols go to review.
        let nonmath=w.glyphs.iter().filter(|g|!g.math);
        let miss=nonmath.clone().filter(|g| !valid(g.route)&&g.route!=UnknownSymbol).count();
        let local_ocr=miss>nonmath.count()/2;
        for (j,g) in w.glyphs.iter().enumerate() {
            let good=valid(g.route);
            let (kind,source,reason)=if g.math {
                ("formula","formula-candidate",if good{FORMULA_FONT}else{FORMULA_UNMAPPED})
            }else if good {
                ("text",g.route.source(),g.route.reason())
            }else if g.route==UnknownSymbol||!local_ocr {
                ("symbol","symbol-review",UnknownSymbol.reason())
            }else {
                ("text","ocr-text",g.route.reason())
            };
            if active.as_ref().is_some_and(|r|r.kind!=kind||r.source!=source) {
                result.extend(active.take());
            }
            let r=active.get_or_insert_with(||Region::new(kind,source,reason,g.bbox_pt,
                good.then_some(String::new()).filter(|_|kind=="text")));
            r.bbox_pt=union(r.bbox_pt,g.bbox_pt);
            r.good_glyphs+=usize::from(good); r.missing_glyphs+=usize::from(!good);
            if kind=="formula"&&!good{r.routing_reason=FORMULA_UNMAPPED;}
            if let Some(t)=&mut r.text{if j==0&&!t.is_empty(){t.push(' ');}t.push_str(&g.text);}
        }
    }
    result.extend(active);
}
pub(crate) fn withheld_formula_boxes(p:&Page)->Vec<Rect>{
    if !p.lines.iter().flat_map(|l|&l.words).flat_map(|w|&w.glyphs)
        .any(|g|g.math&&!valid(g.route)){return Vec::new();}
    plan(p,false).2.into_iter().filter(|r|r.kind=="formula"&&r.missing_glyphs>0).map(|r|r.bbox_pt).collect()
}
fn formula_col(a:Rect,b:Rect)->bool{
    let overlap=a[2].min(b[2])-a[0].max(b[0]);
    let gap=(a[1]-b[3]).max(b[1]-a[3]);
    overlap>0.5*(a[2]-a[0]).min(b[2]-b[0]) && gap<=0.55*(a[3]-a[1]).max(b[3]-b[1])
}
fn midpoint_y(r:Rect)->f64{(r[1]+r[3])/2.}
fn overlap_x(b:Rect,c:Rect)->f64{b[2].min(c[2])-b[0].max(c[0])}
fn fuse_fraction_bars(regions:&mut Vec<Region>,page:&Page){
    for &bar in &page.horizontal_rules {
        let mid=midpoint_y(bar);
        let mut above=false;
        let mut below=false;
        for g in page.lines.iter().flat_map(|l|&l.words).flat_map(|w|&w.glyphs) {
            if !g.math || overlap_x(bar,g.bbox_pt)<=0. {continue;}
            let y=midpoint_y(g.bbox_pt);
            above|=(1. ..=18.).contains(&(mid-y));
            below|=(1. ..=18.).contains(&(y-mid));
            if above&&below{break;}
        }
        if !above||!below{continue;}
        let seeds:Vec<_>=regions.iter().enumerate().filter_map(|(i,r)| {
            (r.kind=="formula" && overlap_x(bar,r.bbox_pt)>0.
                && r.bbox_pt[1]<=mid+17. && r.bbox_pt[3]>=mid-17.).then_some(i)
        }).collect();
        if seeds.is_empty(){continue;}
        let mut picked=vec![false;regions.len()];
        let mut b=bar;
        for i in seeds {picked[i]=true;b=union(b,regions[i].bbox_pt);}
        // Keep an adjacent baseline term (e.g. =m) with its fraction, without taking
        // the surrounding prose or unrelated formula lines in the same column.
        for _ in 0..3 {
            for (i,r) in regions.iter().enumerate() {
                let c=r.bbox_pt;
                if r.kind=="formula"&&!picked[i]&&(midpoint_y(c)-mid).abs()<=8.
                    && (b[0]-c[2]).max(c[0]-b[2])<=9. && (c[0]-bar[0]).abs()<=90. {
                    picked[i]=true;b=union(b,c);
                }
            }
        }
        let mut region=Region::new("formula","formula-candidate",FORMULA_FRACTION,b,None);
        let insertion=picked.iter().position(|v|*v).unwrap_or(0);
        for (r,used) in regions.iter().zip(&picked){if *used{
            region.good_glyphs+=r.good_glyphs;
            region.missing_glyphs+=r.missing_glyphs;
        }}
        if region.missing_glyphs>0{region.routing_reason=FORMULA_UNMAPPED;}
        let mut i=0;
        regions.retain(|_|{let keep=!picked[i];i+=1;keep});
        regions.insert(insertion,region);
    }
}
fn plan(page:&Page,formula_check:bool)->(&'static str,&'static str,Vec<Region>){
    let mut regions=Vec::new();
    for line in &page.lines {append_line(&mut regions,line,&page.horizontal_rules,formula_check);}
    // Numerator, denominator and raised glyphs can occupy distinct baselines in the source.
    let mut merged:Vec<Region>=Vec::new();
    for r in regions {
        if r.kind=="formula"{
            if let Some(last)=merged.iter_mut().rev().take(8)
                .find(|earlier|earlier.kind=="formula"&&formula_col(earlier.bbox_pt,r.bbox_pt)){
                {
                    last.bbox_pt=union(last.bbox_pt,r.bbox_pt);
                    last.good_glyphs+=r.good_glyphs;last.missing_glyphs+=r.missing_glyphs;
                    if last.missing_glyphs>0{last.routing_reason=FORMULA_UNMAPPED;}
                    continue;
                }
            }
        }
        merged.push(r);
    }
    fuse_fraction_bars(&mut merged,page);
    if formula_check { merge_script_pairs(page,&mut merged); }
    let has_good=merged.iter().any(|r|matches!(r.source,"text-layer"|"text-layer-converted"));
    let has_math=merged.iter().any(|r|r.kind=="formula");
    let only_symbols=!merged.is_empty()&&merged.iter().all(|r|r.source=="symbol-review");
    let (source,reason)=if only_symbols {
        ("symbol-review",pdf_text::TextRoute::UnknownSymbol.reason())
    }else if !has_good&&!has_math{
        let reason=if matches!(page.route,pdf_text::TextRoute::MissingLayer){FROM_SCAN}else{page.route.reason()};
        merged=vec![Region::new("text","ocr-text",reason,page_bounds(page),None)];
        ("ocr-text",reason)
    }else if has_good{
        let converted=merged.iter().any(|r|r.source=="text-layer-converted");
        (if converted{"text-layer-converted"}else{"text-layer"},
         if converted{"Ưu tiên lớp chữ PDF, gồm vùng đã đổi mã tiếng Việt."}
         else{"Ưu tiên các vùng lớp chữ dùng được; chỉ raster vùng cần soát."})
    }else if merged.iter().any(|r|r.source=="ocr-text"){
        ("ocr-text","Trang có công thức và vùng chữ không dùng được; chỉ OCR vùng chữ lỗi.")
    }else{("formula-candidate",FORMULA_FONT)};
    for b in &page.images {
        // A scanned page already owns the full-image raster; keep the image region
        // for its source provenance, without a second crop or review row.
        let r=Region::new("image","image",IMAGE,*b,None);
        let where_to=merged.iter().position(|x|{
            x.bbox_pt[1]>=b[3]&&((x.bbox_pt[0]+x.bbox_pt[2]-b[0]-b[2]).abs()<page.width_pt*0.55)
        }).unwrap_or(merged.len());
        merged.insert(where_to,r);
    }
    assign_ids(page.page,&mut merged);
    (source,reason,merged)
}
fn merge_script_pairs(page:&Page,items:&mut Vec<Region>){
    let mut i=0;
    while i+1<items.len(){
        let a=&items[i];let b=&items[i+1];let bounds=union(a.bbox_pt,b.bbox_pt);
        if a.kind=="formula"&&b.kind=="formula"
            && (a.bbox_pt[0]-b.bbox_pt[0]).abs()<18.
            && !page.horizontal_rules.iter().any(|r| r[1]>bounds[1]&&r[3]<bounds[3]&&overlap_x(*r,bounds)>0.){
            let glyphs=region_glyphs(page,bounds);
            let missing=a.missing_glyphs+b.missing_glyphs;
            if glyphs.len()==a.good_glyphs+b.good_glyphs+missing
                && (if missing==0{crate::formula_geometry::rebuild_basic(&glyphs,&[],bounds).is_some()}
                    else{crate::formula_geometry::script_candidate(&glyphs)}){
                let b=items.remove(i+1);items[i].bbox_pt=bounds;items[i].good_glyphs+=b.good_glyphs;
                items[i].missing_glyphs=missing;
                if missing>0{items[i].routing_reason=FORMULA_UNMAPPED;}
                continue;
            }
        }
        i+=1;
    }
}
// A script split into a neighboring box must also block the larger box.
fn possible_detached_script(base:Rect,tail:Rect)->bool {
    let h=base[3]-base[1];
    let t=tail[3]-tail[1];
    h>0. && t>0. && t<=h*0.72
        && tail[0]>=base[2]-t*0.32 && tail[0]<=base[2]+t*0.65
        && (midpoint_y(tail)-midpoint_y(base)).abs()>=h*0.28
        && tail[1]<=base[3]+t*0.55 && tail[3]>=base[1]-t*0.55
}
fn region_glyphs(p:&Page,b:Rect)->Vec<&pdf_text::Glyph>{
    p.lines.iter().flat_map(|l|&l.words).flat_map(|w|&w.glyphs).filter(|g|{
        let r=g.bbox_pt;let x=(r[0]+r[2])*0.5;let y=midpoint_y(r);
        x>=b[0]&&x<=b[2]&&y>=b[1]&&y<=b[3]&&(!valid(g.route)||!g.text.trim().is_empty())
    }).collect()
}
fn assign_ids(page:u32,regions:&mut [Region]){
    for (i,r) in regions.iter_mut().enumerate(){r.id=format!("p{page:04}-{}-{:04}",r.kind,i+1);}
}
struct OcrBox {text:String,bbox_px:[u32;4]}
struct OcrLines {width_px:u32,height_px:u32,lines:Vec<OcrBox>}
fn parse_ocr(bytes:&[u8])->Result<BTreeMap<String,OcrLines>>{
    let root:serde_json::Value=serde_json::from_slice(bytes)?;
    let root=root.as_object().ok_or("Dữ liệu dòng OCR không phải bảng.")?;
    if root.len()>JOB_LIMIT{return Err("Quá nhiều vùng OCR trong kết quả.".into());}
    root.iter().map(|(id,entry)|{
        let n=|key:&str|entry[key].as_u64().and_then(|x|u32::try_from(x).ok()).ok_or("Kích thước raster OCR không hợp lệ.");
        let lines=entry["lines"].as_array().ok_or("Thiếu danh sách dòng OCR.")?;
        if lines.len()>crate::MAX_ROWS{return Err("Quá nhiều dòng OCR trong vùng.".into());}
        let lines=lines.iter().map(|l|{
            let bounds=l["bbox_px"].as_array().ok_or("Thiếu khung dòng OCR.")?;
            if bounds.len()!=4{return Err("Khung OCR cần bốn tọa độ.".into());}
            let mut bbox_px=[0;4];
            for (p,c) in bbox_px.iter_mut().zip(bounds) {
                *p=c.as_u64().and_then(|x|u32::try_from(x).ok()).ok_or("Tọa độ OCR phải là số nguyên không âm.")?;
            }
            let text=l["text"].as_str().ok_or("Thiếu chữ dòng OCR.")?;
            if text.len()>16384||text.trim().is_empty(){return Err("Dòng OCR rỗng hoặc quá dài.".into());}
            Ok(OcrBox{text:text.to_owned(),bbox_px})
        }).collect::<Result<Vec<_>>>()?;
        Ok((id.clone(),OcrLines{width_px:n("width_px")?,height_px:n("height_px")?,lines}))
    }).collect()
}
fn points(crop:Rect,w:u32,h:u32,b:[u32;4])->Result<Rect>{
    if b[0]>=b[2]||b[1]>=b[3]||b[2]>w||b[3]>h||w.saturating_mul(h)>8_000_000 {
        return Err("Khung dòng OCR không hợp lệ.".into());
    }
    if !crop.iter().all(|x|x.is_finite())||crop[0]>=crop[2]||crop[1]>=crop[3]{
        return Err("Khung ảnh đầu vào không hợp lệ.".into());
    }
    let x=|i:u32|crop[0]+f64::from(i)/f64::from(w)*(crop[2]-crop[0]);
    let y=|i:u32|crop[1]+f64::from(i)/f64::from(h)*(crop[3]-crop[1]);
    Ok([x(b[0]),y(b[1]),x(b[2]),y(b[3])])
}
fn put(path:&Path,bytes:&[u8])->Result<()> {
    fs::OpenOptions::new().write(true).create_new(true).open(path)?.write_all(bytes)?;
    Ok(())
}
fn ms(start:Instant)->f64 {start.elapsed().as_secs_f64()*1000.}
fn own_peak()->Option<usize>{
    use windows::Win32::System::{
        ProcessStatus::{GetProcessMemoryInfo,PROCESS_MEMORY_COUNTERS},Threading::GetCurrentProcess,
    };
    let n=std::mem::size_of::<PROCESS_MEMORY_COUNTERS>() as u32;
    let mut data=PROCESS_MEMORY_COUNTERS{cb:n,..Default::default()};
    unsafe {GetProcessMemoryInfo(GetCurrentProcess(),&mut data,n).ok().map(|_|data.PeakWorkingSetSize)}
}
pub(crate) fn run(input:&Path,out:&Path,formula_check:bool)->Result<()>{
    use std::os::windows::fs::OpenOptionsExt;
    let start=Instant::now();
    // Permit additional readers (including WinRT), not writers or replacement while the review is built.
    let _immutable=fs::OpenOptions::new().read(true).share_mode(1).open(input)
        .map_err(|_|"Không mở được PDF ở chế độ khóa chỉ đọc.")?;
    let (pages,sha)=pdf_text::read(input)?;
    let extract_ms=ms(start);
    if pages.is_empty(){return Err("PDF không có trang để định tuyến.".into());}
    let mut page_plan_ms=Vec::new();
    let mut planned:Vec<_>=pages.iter().map(|p| {
        let ts=Instant::now();let result=plan(p,formula_check);page_plan_ms.push(ms(ts));result
    }).collect();
    let total_jobs=planned.iter().flat_map(|x|&x.2).filter(|x|x.needs_raster()).count();
    if total_jobs>JOB_LIMIT{return Err("Quá nhiều vùng cần raster cùng lúc; hãy chia tài liệu thành tệp nhỏ hơn.".into());}
    fs::create_dir(out).map_err(|_|"Hãy dùng thư mục kết quả mới, chưa tồn tại.")?;
    let crops=out.join("crops");
    let ocr_inputs=out.join("ocr-inputs");
    let ocr_out=out.join("ocr-raw");
    let mut raster=if total_jobs==0{None}else{
        fs::create_dir(&crops)?;
        Some(Renderer::open(input)?)
    };
    let mut image_data=BTreeMap::new();
    let mut raster_size=0;
    let mut ocr_count=0;
    let mut formula_count=0;
    let render_start=Instant::now();
    let mut page_raster_ms=Vec::new();
    let mut job_count=total_jobs;
    for (page,(_,_,regions)) in pages.iter().zip(&mut planned){
        if !regions.iter().any(Region::needs_raster){continue;}
        let ts=Instant::now();
        let image=raster.as_ref().ok_or("Thiếu bộ render.")?.page(page.page,page.width_pt,page.height_pt)?;
        if page.lines.is_empty() {
            if let Some(index)=regions.iter().position(|r|r.source=="ocr-text"){
                if let Some(columns)=pdf_raster::scan_columns(&image,page_bounds(page)){
                    let extra=columns.len()-1;
                    if job_count+extra<=JOB_LIMIT {
                        job_count+=extra;
                        regions.splice(index..index+1,columns.into_iter().map(|b|Region::new("text","ocr-text",
                            "Trang scan có khoảng trắng dọc ổn định; OCR từng cột theo thứ tự.",b,None)));
                        assign_ids(page.page,regions);
                    }
                }
            }
        }
        let prose:Vec<_>=if formula_check{regions.iter().filter(|r|r.kind=="text" && r.text.is_some())
            .map(|r|r.bbox_pt).collect()}else{vec![]};
        for r in regions.iter_mut().filter(|r|r.needs_raster()){
            let full=page_bounds(page);
            // Keep default 8 pt math padding. In R6 shrink only sides with nearby native prose.
            let wanted=if r.kind=="formula" && formula_check{formula_crop(r.bbox_pt,full,&prose)}
                else{expanded(r.bbox_pt,full,if r.kind=="formula"{8.}else{3.})};
            let (bytes,bounds)=pdf_raster::crop(&image,full,wanted)?;
            raster_size+=bytes.len();
            if raster_size>RASTER_LIMIT{return Err("Tổng ảnh soát vượt 32 MiB; hãy chia tài liệu.".into());}
            let file=format!("{}.png",r.id);
            if r.source=="ocr-text"{
                if ocr_count==0 {fs::create_dir(&ocr_inputs)?;}
                put(&ocr_inputs.join(&file),&bytes)?;
                ocr_count+=1;
                r.image=Some(format!("ocr-inputs/{file}"));
            }else{
                put(&crops.join(&file),&bytes)?;
                formula_count+=usize::from(r.kind=="formula");
                r.image=Some(format!("crops/{file}"));
            }
            r.crop_bbox_pt=Some(bounds);
            image_data.insert(r.id.clone(),STANDARD.encode(&bytes));
        }
        page_raster_ms.push(json!({"page":page.page,"raster_and_crop_ms":ms(ts)}));
    }
    let render_ms=ms(render_start);
    drop(raster.take());
    let ocr_start=Instant::now();
    let (mut ocr,mut raw)=if ocr_count>0{
        crate::ocr::text_with_layout(&ocr_inputs,&ocr_out)?;
        let ocr=parse_ocr(&crate::read_bounded(&ocr_out.join("line-boxes.json"),8<<20)?)?;
        let raw=crate::parse(&crate::read_bounded(&ocr_out.join("predictions.json"),crate::MAX_JSON)?)?;
        if ocr.len()!=ocr_count||raw.len()!=ocr_count{return Err("Số vùng kết quả OCR không khớp.".into());}
        (ocr,raw)
    }else{(BTreeMap::new(),BTreeMap::new())};
    let ocr_wall_ms=if ocr_count>0{ms(ocr_start)}else{0.};
    let mut reviews=Vec::new();
    let mut predictions=BTreeMap::new();
    let mut result=Vec::new();
    let mut page_active_ms=Vec::new();
    for (page,(source,reason,regions)) in pages.iter().zip(planned){
        let ts=Instant::now();
        let mut finalized=Vec::new();
        for r in regions {
            if r.source!="ocr-text" {
                finalized.push((r,None));
                continue;
            }
            let data=ocr.remove(&r.id).ok_or("Thiếu tọa độ OCR của vùng.")?;
            let full_text=raw.remove(&r.id).ok_or("Thiếu chữ thô OCR của vùng.")?;
            let exact_crop=r.crop_bbox_pt.ok_or("Thiếu tọa độ ảnh đầu vào.")?;
            if data.width_px==0||data.height_px==0||data.lines.len()>crate::MAX_ROWS||
                data.width_px.saturating_mul(data.height_px)>8_000_000{
                return Err("Bảng dòng OCR vượt giới hạn hoặc không hợp lệ.".into());
            }
            if data.lines.is_empty(){
                // Keep full output in ocr-raw. Don't invent a line position from it.
                let mut missing=r;
                if full_text.trim().is_empty(){missing.routing_reason="OCR không tìm thấy dòng chữ nào; so ảnh gốc.";}
                else{missing.routing_reason="OCR trả chữ nhưng không có khung dòng xác minh; xem ảnh và dữ liệu thô.";}
                let key=missing.id.clone();
                finalized.push((missing,Some(key)));
            }else {
                for line in data.lines{
                    if line.text.len()>16384||line.text.trim().is_empty(){return Err("Dòng OCR rỗng hoặc quá dài.".into());}
                    let b=points(exact_crop,data.width_px,data.height_px,line.bbox_px)?;
                    let mut next=Region::new("text","ocr-text",r.routing_reason,b,Some(line.text));
                    next.image=r.image.clone();
                    next.good_glyphs=r.good_glyphs;
                    next.missing_glyphs=r.missing_glyphs;
                    next.crop_bbox_pt=Some(exact_crop);
                    finalized.push((next,Some(r.id.clone())));
                }
            }
        }
        for (i,(r,image_key)) in finalized.iter_mut().enumerate(){
            let key=image_key.clone().or_else(||r.image.is_some().then(||r.id.clone()));
            // The persisted original crop filename is independent of line/reading-order IDs.
            r.id=format!("p{:04}-{}-{:04}",page.page,r.kind,i+1);
            if r.kind=="image"{continue;}
            if r.text.as_ref().is_some_and(|s|s.len()>16384)||reviews.len()>=crate::MAX_ROWS{
                return Err("Dòng/vùng vượt giới hạn của màn soát.".into());
            }
            if let Some(text)=&r.text{predictions.insert(r.id.clone(),text.clone());}
            let hash=Sha256::digest(format!("{sha}:{}:{:?}:{:?}",r.id,r.bbox_pt,r.image).as_bytes());
            let mut review_row=json!({"id":r.id,"kind":if r.kind=="symbol"{"text"}else{r.kind},"raw":r.text,"hash":format!("{hash:x}"),
                "png":null,"imageKey":key,"source":r.source,"routing_reason":r.routing_reason,
                "informational":(r.kind=="text"&&r.text.is_none())||r.kind=="symbol",
                "unknownSymbol":r.kind=="symbol",
                "sourceLabel":format!("Trang {} · {} · {}",page.page,r.source,r.routing_reason)});
            if formula_check && r.kind=="formula" {
                review_row["formulaCheck"]=json!({"review_state":"image_required", "status":"no_prediction",
                    "reason":"Chưa có kết quả kiểm chéo; phải so ảnh trước khi duyệt."});
            }
            reviews.push(review_row);
        }
        let mut entry=pdf_text::page_structure(page);
        entry["source"]=json!(source);
        entry["routing_reason"]=json!(reason);
        let fragments:Vec<_>=finalized.iter().enumerate().map(|(i,(r,_))| formula_check && r.kind=="formula" && (
            (r.missing_glyphs==1 && r.good_glyphs==0) ||
            finalized.iter().enumerate().any(|(j,(other,_))| i!=j && other.kind=="formula" &&
                (possible_detached_script(r.bbox_pt,other.bbox_pt)||possible_detached_script(other.bbox_pt,r.bbox_pt)))
        )).collect();
        entry["regions"]=json!(finalized.into_iter().zip(fragments).map(|((r,_),fragment)|{
            let mut row=r.json();
            if formula_check && r.kind=="formula"{
                if fragment {row["formula_fragment"]=json!(true);}
                if let Some(encoded)=r.image.as_deref().and_then(|s|s.strip_prefix("crops/")).and_then(|s|s.strip_suffix(".png"))
                    .and_then(|key|image_data.get(key)){
                    if let Ok(bytes)=STANDARD.decode(encoded){
                        row["crop_sha256"]=json!(format!("{:x}",Sha256::digest(bytes)));
                    }
                }
                let glyphs=region_glyphs(page,r.bbox_pt);
                if !fragment && !glyphs.is_empty() && r.missing_glyphs==0 && glyphs.len()==r.good_glyphs
                    && glyphs.iter().all(|g|valid(g.route)){
                    row["formula_layer"]=json!(glyphs.iter().map(|g|g.text.as_str()).collect::<String>());
                    if let Some((latex,proved))=crate::formula_geometry::rebuild_with_proof(&glyphs,&page.horizontal_rules,r.bbox_pt){
                        row["formula_rebuilt"]=json!(latex);
                        if !proved {row["formula_geometry_advisory"]=json!(true);}
                    }
                }
            }
            row
        }).collect::<Vec<_>>());
        result.push(entry);
        let raster=page_raster_ms.iter().find(|v|v["page"].as_u64()==Some(u64::from(page.page)))
            .and_then(|v|v["raster_and_crop_ms"].as_f64()).unwrap_or(0.);
        let plan=page_plan_ms[page_active_ms.len()];
        let assemble=ms(ts);
        page_active_ms.push(json!({"page":page.page,"extract_ms":page.extract_ms,"plan_ms":plan,
            "raster_ms":raster,"assemble_ms":assemble,"active_excludes_shared_ocr_ms":page.extract_ms+plan+raster+assemble}));
    }
    if !ocr.is_empty()||!raw.is_empty(){return Err("Kết quả OCR thừa vùng ngoài yêu cầu.".into());}
    let pred=serde_json::to_vec_pretty(&predictions)?;
    if reviews.is_empty()||pred.len()>crate::MAX_JSON as usize{return Err("Không có vùng soát hoặc bản nháp quá lớn.".into());}
    put(&out.join("predictions.json"),&pred)?;
    put(&out.join("layout.json"),&serde_json::to_vec_pretty(&json!({
        "schema":2,"units":"pt-top-left","source_sha256":sha,"render_dpi":pdf_raster::DPI,"pages":result
    }))?)?;
    let mut review=json!({"demo":false,"rows":reviews,
        "pdfTextReview":true,"pdfSourceNote":pdf_text::review_note(&pages),"rasterImages":image_data});
    if formula_check{
        review["source_sha256"]=json!(sha);
        put(&out.join("formula-review-data.json"),&serde_json::to_vec(&review)?)?;
    }
    crate::write_review_page(&out.join("review.html"),review)?;
    put(&out.join("route-timing.json"),&serde_json::to_vec_pretty(&json!({
        "extract_ms":extract_ms,"raster_ms":render_ms,"ocr_wall_ms":ocr_wall_ms,
        "elapsed_ms":ms(start),"formula_candidates":formula_count,"ocr_requests":ocr_count,
        "peak_parent_working_set_bytes":own_peak(),"rasterized_bytes":raster_size,
        "page_raster":page_raster_ms,"page_active":page_active_ms
    }))?)?;
    println!("Đã định tuyến {} trang: {} yêu cầu OCR chữ, {} ứng viên công thức.",pages.len(),ocr_count,formula_count);
    Ok(())
}
#[cfg(test)]
mod tests{
    use super::*;

    #[test]
    fn real_pdf_routes_inline_math_separately_without_changing_prose_or_default(){
        let path=Path::new(env!("CARGO_MANIFEST_DIR")).join("tests/fixtures/r7-inline-notation.pdf");
        let (pages,_)=pdf_text::read(&path).unwrap();
        let page=&pages[0];
        let old=plan(page,false).2;
        assert!(old.iter().any(|r|r.text.as_deref()==Some("Compare v⃗")));
        let regions=plan(page,true).2;
        assert_eq!(regions.iter().filter(|r|r.text.as_deref()==Some("Compare")).count(),2);
        assert!(regions.iter().any(|r|r.text.as_deref().is_some_and(|t|t.contains("Keep note")&&t.ends_with('1'))));
        let layers:Vec<String>=regions.iter().filter(|r|r.kind=="formula").map(|r|
            region_glyphs(page,r.bbox_pt).iter().map(|g|g.text.as_str()).collect()).collect();
        assert!(layers.iter().any(|s|s=="v⃗"),"{layers:?}");
        assert!(layers.iter().any(|s|s=="m2"),"{layers:?}");
    }
    #[test]fn inline_crop_keeps_a_true_coefficient(){
        let bounds=[50.,40.,72.,62.]; // leading digit starts at 50
        let full=[0.,0.,200.,200.];
        assert_eq!(formula_crop(bounds,full,&[]),[42.,32.,80.,70.]);
        assert_eq!(formula_crop(bounds,full,&[[37.,39.,49.,51.],[73.,44.,98.,59.]]),[49.5,32.,72.5,70.]);
        assert_eq!(formula_crop(bounds,full,&[[37.,7.,49.,16.]]),[42.,32.,80.,70.]);
        assert_eq!(formula_crop(bounds,full,&[[37.,40.,50.,56.]]),[50.,32.,80.,70.]);
    }

    #[test]
    fn measured_pixels_project_with_odd_dimensions_and_offsets() {
        let r=points([15.5,24.,55.5,54.],121,91,[0,13,121,91]).unwrap();
        assert_eq!(r,[15.5,24.+13.*30./91.,55.5,54.]);
        assert!(points([0.,0.,40.,30.],121,91,[0,0,122,91]).is_err());
        assert!(points([0.,0.,40.,30.],121,91,[0,0,0,91]).is_err());
    }
    #[test]
    fn preserves_documented_broken_layer_reasons() {
        use pdf_text::{TextRoute::*,Word};
        let b=[30.,40.,150.,56.];
        let line=Line{id:"control".into(),bbox_pt:b,text:"Kh«ng râ".into(),
            words:vec![Word{bbox_pt:b,text:"Kh«ng râ".into(),font:"Helvetica".into(),glyphs:vec![],route:Simple}],route:Suspicious};
        let mut desired=Vec::new();
        append_line(&mut desired,&line,&[],false);
        assert_eq!(desired.len(),1);
        assert_eq!(desired[0].source,"ocr-text");
        assert_eq!(desired[0].routing_reason,Suspicious.reason());
        let page=Page{page:1,width_pt:420.,height_pt:595.,lines:vec![line],images:vec![],cmap_warnings:vec![],print_to_pdf:false,horizontal_rules:vec![],extract_ms:0.,route:Suspicious};
        let (source,reason,regions)=plan(&page,false);
        assert_eq!((source,reason),("ocr-text",Suspicious.reason()));
        assert_eq!(regions[0].bbox_pt,[0.,0.,420.,595.]);
    }
    #[test]
    fn conservative_font_and_density() {
        assert!(math_font("AEFBGB+CambriaMath"));
        assert!(math_font("MT Extra"));
        assert!(!math_font("Arial"));
        assert!(!math_font("NonsymbolFace"));
        assert!(density("R = U÷I"));
        assert!(!density("A long note that mentions current at 5 m/s²"));
        assert!(!density("Ω"));
    }
    #[test]
    fn print_fraction_cannot_ignore_the_adjacent_unmapped_exponent() {
        // Relative placement as in DEV Print, independent synthetic shape.
        let body=[40.,40.,52.,67.];
        assert!(possible_detached_script(body,[52.,37.,56.6,45.]));
        assert!(possible_detached_script(body,[52.,64.,56.6,71.]));
        assert!(!possible_detached_script(body,[52.,49.,56.6,57.]));
        assert!(!possible_detached_script(body,[68.,37.,72.6,45.]));
    }
    #[test]
    fn preserves_asymmetric_formula_stack_only() {
        assert!(formula_col([20.,20.,36.,32.],[22.,35.,41.,46.]));
        assert!(!formula_col([20.,20.,36.,32.],[40.,35.,61.,46.]));
        assert!(!formula_col([20.,20.,36.,32.],[22.,55.,41.,66.]));
    }
}
