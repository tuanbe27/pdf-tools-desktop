//! Experimental extraction of horizontal PDF text. Coordinates describe glyph advances,
//! not exact outlines. No OCR and no mutation of the input PDF.
use crate::{read_bounded, Result};
#[path = "legacy_pdf.rs"]
mod legacy;
use legacy::LegacyFont;
#[path = "cmap_r5.rs"]
mod cmap_r5;
use cmap_r5::Cmap;
use lopdf::{content::Content, Dictionary, Document, Encoding, Object};
use serde_json::json;
use sha2::Digest;
use std::{collections::BTreeMap, fs, io::Write, path::Path};

type Rect = [f64; 4];
type Matrix = [f64; 6];
const ID: Matrix = [1., 0., 0., 1., 0., 0.];
const FILE_LIMIT: u64 = 64 << 20;
const GLYPH_LIMIT: usize = 50_000;
const PAGE_LIMIT: usize = 200;
const STREAM_LIMIT: usize = 16 << 20;
const OP_LIMIT: usize = 100_000;
fn xy(m: Matrix, x: f64, y: f64) -> (f64, f64) {
    let [a,b,c,d,e,f] = m;
    (a*x+c*y+e,b*x+d*y+f)
}
fn multiply(m:Matrix,n:Matrix)->Matrix {
    let [a,b,c,d,_,_] = m;
    let [p,q,r,s,t,u] = n;
    let (x,y) = xy(m,t,u);
    [a*p+c*q,b*p+d*q,a*r+c*s,b*r+d*s,x,y]
}
fn shift(m:Matrix,x:f64,y:f64)->Matrix { multiply(m,[1.,0.,0.,1.,x,y]) }
fn number(o:&Object)->Option<f64>{
    let x=f64::from(o.as_float().ok()?);
    (x.is_finite() && x.abs()<=1e7).then_some(x)
}
fn numbers<const N:usize>(a:&[Object])->Option<[f64;N]>{
    let mut v=[0.;N];
    for (x,o) in v.iter_mut().zip(a.get(..N)?) {*x=number(o)?;}
    Some(v)
}
fn pdf_name<'a>(f:&'a Dictionary,k:&[u8])->Option<&'a [u8]> { f.get(k).ok()?.as_name().ok() }
fn pdf_num(f:&Dictionary,k:&[u8])->Option<f64>{number(f.get(k).ok()?)}
fn pdf_dict<'a>(d:&'a Document,f:&'a Dictionary,k:&[u8])->Option<&'a Dictionary>{f.get_deref(k,d).ok()?.as_dict().ok()}
fn union(a:Rect,b:Rect)->Rect {[a[0].min(b[0]),a[1].min(b[1]),a[2].max(b[2]),a[3].max(b[3])]}
struct Geometry { media:Rect, rotate:i64, width:f64,height:f64 }
impl Geometry {
    fn new(doc:&Document,id:lopdf::ObjectId)->Option<Self>{
        let get=|key:&[u8]|{
            let mut parent=id;
            for _ in 0..32 {
                let o=doc.get_dictionary(parent).ok()?;
                if let Ok(value)=o.get_deref(key,doc){return Some(value);}
                parent=o.get(b"Parent").ok()?.as_reference().ok()?;
            }
            None
        };
        let box_for=|key:&[u8]|numbers::<4>(get(key)?.as_array().ok()?);
        let media=box_for(b"MediaBox")?;
        let rect=box_for(b"CropBox").map(|x|[x[0].max(media[0]),x[1].max(media[1]),x[2].min(media[2]),x[3].min(media[3])]).unwrap_or(media);
        let rotate=get(b"Rotate").and_then(|r|r.as_i64().ok()).unwrap_or(0).rem_euclid(360);
        let w=rect[2]-rect[0];
        let h=rect[3]-rect[1];
        if !(0.1..=20_000.).contains(&w)||!(0.1..=20_000.).contains(&h)||rotate%90!=0{return None;}
        let (width,height)=if rotate%180==0 {(w,h)}else{(h,w)};
        Some(Self{media:rect,rotate,width,height})
    }
    fn bbox(&self,m:Matrix,w:f64,b:f64,t:f64)->Option<Rect>{
        let [l,bottom,r,top]=self.media;
        let mut bbox=[f64::INFINITY,f64::INFINITY,f64::NEG_INFINITY,f64::NEG_INFINITY];
        for (dx,dy) in [(0.,b),(w,b),(0.,t),(w,t)] {
            let (x,y)=xy(m,dx,dy);
            let (px,py)=match self.rotate{90=>(y-bottom,x-l),180=>(r-x,y-bottom),270=>(top-y,r-x),_=>(x-l,top-y)};
            if !px.is_finite()||!py.is_finite(){return None;}
            bbox=union(bbox,[px,py,px,py]);
        }
        for i in [0,2]{bbox[i]=bbox[i].clamp(0.,self.width);}
        for i in [1,3]{bbox[i]=bbox[i].clamp(0.,self.height);}
        (bbox[2]>bbox[0]&&bbox[3]>bbox[1]).then_some(bbox)
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub(crate) enum TextRoute {
    Native,
    Simple,
    Tcvn3,
    Vni,
    MixedLegacy,
    MissingLayer,
    MissingMap,
    BrokenCmap,
    BadCode,
    Suspicious,
    UnknownSymbol,
}
impl TextRoute {
    pub(crate) fn source(self) -> &'static str {
        match self {
            Self::Native | Self::Simple => "text-layer",
            Self::Tcvn3 | Self::Vni | Self::MixedLegacy => "text-layer-converted",
            Self::UnknownSymbol => "symbol-review",
            _ => "ocr-text",
        }
    }
    pub(crate) fn reason(self) -> &'static str {
        match self {
            Self::Native => "Lớp chữ có ánh xạ ToUnicode hợp lệ cho ký tự.",
            Self::Simple => "Đọc từ mã chữ đơn của PDF, không cần OCR.",
            Self::Tcvn3 => "Đổi byte TCVN3 sang tiếng Việt Unicode.",
            Self::Vni => "Đổi byte VNI Windows sang tiếng Việt Unicode.",
            Self::MixedLegacy => "Lớp chữ gồm các vùng đã đổi từ TCVN3 và VNI.",
            Self::MissingLayer => "Không tìm thấy lớp chữ dùng được; chờ OCR.",
            Self::MissingMap => "Không có ánh xạ Unicode hoặc bảng mã đáng tin cậy; chờ OCR.",
            Self::BrokenCmap => "ToUnicode hỏng, thiếu ánh xạ hoặc trả về ký tự không dùng được; chờ OCR.",
            Self::BadCode => "Có byte không hợp lệ trong bảng mã chữ của phông; chờ OCR.",
            Self::UnknownSymbol => "Ký hiệu chưa rõ; so với ảnh gốc.",
            Self::Suspicious => "Lớp chữ có dấu hiệu sai bảng mã; chờ OCR.",
        }
    }
    fn merge(self, other: Self) -> Self {
        if self == Self::Suspicious || other == Self::Suspicious { return Self::Suspicious; }
        let good = |r:Self| matches!(r.source(),"text-layer"|"text-layer-converted");
        match (good(self),good(other)) {
            (true,false)=>return self,
            (false,true)=>return other,
            (false,false)=>return if self==Self::UnknownSymbol {other}else{self},
            _=>{}
        }
        match (self, other) {
            (Self::Tcvn3, Self::Vni) | (Self::Vni, Self::Tcvn3)
            | (Self::MixedLegacy, _) | (_, Self::MixedLegacy) => Self::MixedLegacy,
            (Self::Tcvn3, _) | (_, Self::Tcvn3) => Self::Tcvn3,
            (Self::Vni, _) | (_, Self::Vni) => Self::Vni,
            (Self::Simple, _) | (_, Self::Simple) => Self::Simple,
            _ => Self::Native,
        }
    }
}

fn private_use(c:char)->bool {
    matches!(c,'\u{e000}'..='\u{f8ff}'|'\u{f0000}'..='\u{ffffd}'|'\u{100000}'..='\u{10fffd}')
}
pub(crate) fn math_name(name:&str)->bool {
    let base=name.split_once('+').map_or(name,|(_,rest)|rest);
    let s:String=base.chars().filter(|c|c.is_ascii_alphanumeric()).flat_map(char::to_lowercase).collect();
    s=="mtextra"||s.starts_with("cambriamath")||s.starts_with("stixtwomath")||
        s.starts_with("cmsy")||s.starts_with("cmex")||s.starts_with("latinmodernmath")
}
fn has_math_table(data:&[u8])->bool {
    if !data.starts_with(b"\0\x01\0\0") && !data.starts_with(b"OTTO") {return false;}
    let Some(n)=data.get(4..6)else{return false;};
    let count=u16::from_be_bytes([n[0],n[1]]) as usize;
    if count > 256 {return false;}
    data.get(12..12+count*16).is_some_and(|t|t.chunks_exact(16).any(|r| {
        let offset=u32::from_be_bytes([r[8],r[9],r[10],r[11]]) as usize;
        let len=u32::from_be_bytes([r[12],r[13],r[14],r[15]]) as usize;
        &r[..4]==b"MATH" && len>=10 && offset.checked_add(len).is_some_and(|end|end<=data.len())
    }))
}
fn symbol_subset(name:&str)->&str {
    name.split_once('+').filter(|(pre,_)|pre.len()==6&&pre.bytes().all(|b|b.is_ascii_uppercase()))
        .map_or(name,|(_,base)|base)
}
// Adobe PDF Reference, Appendix D, Symbol Encoding: octal 267 = 0xB7 = bullet.
fn adobe_symbol(code:u8)->Option<char> {
    match code {0xb7=>Some('•'),_=>None}
}
fn usable_unicode(text: &str) -> bool {
    !text.is_empty() && text.chars().all(|ch| !ch.is_control()
        && !matches!(ch, '�' | '\u{e000}'..='\u{f8ff}' | '\u{f0000}'..='\u{ffffd}' | '\u{100000}'..='\u{10fffd}'))
}

struct Font<'a>{
    name:String,
    to_unicode:bool,
    cid:bool,
    math:bool,
    symbol:bool,
    adobe_symbol:bool,
    legacy:Option<LegacyFont>,
    encoding:Option<Encoding<'a>>,
    cmap:Option<Cmap>,
    cmap_ref:Option<lopdf::ObjectId>,
    widths:BTreeMap<u32,f64>,
    default_width:f64,
    ascent:f64,
    descent:f64,
}
impl<'a> Font<'a>{
    fn from_pdf(doc:&'a Document,d:&'a Dictionary)->Self{
        let cid=pdf_name(d,b"Subtype")==Some(b"Type0");
        let to_unicode=d.has(b"ToUnicode");
        let cmap_ref=d.get(b"ToUnicode").ok().and_then(|v|v.as_reference().ok());
        let cmap=if to_unicode {
            Some(d.get_deref(b"ToUnicode",doc).ok().and_then(|v|v.as_stream().ok())
                .and_then(|v|v.get_plain_content().ok())
                .map_or_else(Cmap::bad,|data|Cmap::parse(&data)))
        } else {None};
        let encoding=if !to_unicode && !cid && (!d.has(b"Encoding")||pdf_name(d,b"Encoding").is_some()){
            d.get_font_encoding(doc).ok()
        } else {None};
        let resolve=|o:&'a Object|if let Object::Reference(id)=o{doc.get_object(*id).ok()}else{Some(o)};
        let descendant=d.get_deref(b"DescendantFonts",doc).ok().and_then(|o|o.as_array().ok())
            .and_then(|a|a.first()).and_then(resolve).and_then(|o|o.as_dict().ok());
        let metrics=descendant.unwrap_or(d);
        let descriptor=pdf_dict(doc,metrics,b"FontDescriptor");
        let mut widths=BTreeMap::new();
        if cid {
            if let Ok(w)=metrics.get_deref(b"W",doc).and_then(Object::as_array){
                let mut i=w.iter();
                while let (Some(start),Some(item))=(i.next(),i.next()){
                    let Ok(start)=start.as_i64() else{break};
                    if !(0..=65535).contains(&start){break;}
                    if let Ok(array)=item.as_array(){
                        for (k,item) in array.iter().take(65536-start as usize).enumerate(){
                            if let Some(num)=number(item){widths.insert(start as u32+k as u32,num);}
                        }
                    }else{
                        let (Ok(end),Some(num))=(item.as_i64(),i.next().and_then(number))else{break};
                        if (start..=65535).contains(&end){for code in start..=end{widths.insert(code as u32,num);}}
                    }
                }
            }
        }else{
            let start=pdf_num(d,b"FirstChar").unwrap_or(0.).clamp(0.,255.) as usize;
            if let Ok(w)=d.get_deref(b"Widths",doc).and_then(Object::as_array){
                for (i,o) in w.iter().take(256-start).enumerate(){if let Some(x)=number(o){widths.insert((start+i) as u32,x);}}
            }
        }
        let font_name=pdf_name(d,b"BaseFont").or_else(||pdf_name(d,b"Name")).unwrap_or(b"?");
        let name:String=String::from_utf8_lossy(font_name).chars().take(160).collect();
        let base=symbol_subset(&name);
        let symbol=matches!(base,"Symbol"|"SymbolMT"|"Wingdings"|"Wingdings-Regular");
        let adobe_symbol=!cid && !to_unicode && matches!(base,"Symbol"|"SymbolMT")
            && (!d.has(b"Encoding")||pdf_name(d,b"Encoding")==Some(b"SymbolEncoding"));
        let math=math_name(&name)||descriptor.and_then(|v|v.get_deref(b"FontFile2",doc).ok())
            .and_then(|v|v.as_stream().ok()).filter(|v|v.content.len()<=1<<20)
            .and_then(|v|v.get_plain_content().ok()).filter(|v|v.len()<=2<<20)
            .is_some_and(|data|has_math_table(&data));
        let simple=matches!(pdf_name(d,b"Subtype"),Some(b"TrueType"|b"Type1"|b"MMType1"|b"Type3"));
        // A PDF /Type0 CID is not an original legacy byte. A present but
        // damaged CMap is also not permission to infer a different code page.
        let legacy=if !to_unicode && simple {LegacyFont::identify(&name)}else{None};
        Self{
            name,to_unicode,cid,math,symbol,adobe_symbol,legacy,encoding,cmap,cmap_ref,widths,
            default_width: if cid {pdf_num(metrics,b"DW").unwrap_or(1000.)}else{descriptor.and_then(|f|pdf_num(f,b"MissingWidth")).filter(|x|*x>0.).unwrap_or(500.)},
            ascent:descriptor.and_then(|f|pdf_num(f,b"Ascent")).filter(|x|*x>0. && *x<3500.).unwrap_or(800.)/1000.,
            descent:descriptor.and_then(|f|pdf_num(f,b"Descent")).filter(|x|*x<0. && *x> -3500.).unwrap_or(-200.)/1000.,
        }
    }
    fn next(&self,bytes:&[u8])->(String,usize,TextRoute){
        if let Some(legacy)=self.legacy {
            let route=match legacy {
                LegacyFont::Tcvn3{..}=>TextRoute::Tcvn3,
                LegacyFont::Vni=>TextRoute::Vni,
            };
            return match legacy.single(bytes[0]) {
                Some(ch)=>(ch.to_string(),1,route),
                None=>("�".into(),1,TextRoute::BadCode),
            };
        }
        if let Some(map)=&self.cmap {
            let (mapped,width)=map.next(bytes,if self.cid{2}else{1});
            return match mapped {
                Some(value) if value.chars().any(private_use) => ("�".into(),width,TextRoute::UnknownSymbol),
                Some(value)=>(value.to_owned(),width,
                    if usable_unicode(value){TextRoute::Native}else{TextRoute::BrokenCmap}),
                None=>("�".into(),width,TextRoute::BrokenCmap),
            };
        }
        if self.symbol {
            if self.adobe_symbol {
                if let Some(ch)=adobe_symbol(bytes[0]){return (ch.to_string(),1,TextRoute::Simple);}
            }
            return ("�".into(),if self.cid{2.min(bytes.len())}else{1},TextRoute::UnknownSymbol);
        }
        match &self.encoding{
            Some(e @ Encoding::OneByteEncoding(_))=>{
                if let Some(text)=Document::decode_text(e,&bytes[..1]).ok().filter(|s|usable_unicode(s)){
                    return (text,1,TextRoute::Simple);
                }
                return ("�".into(),1,TextRoute::BadCode);
            }
            _=>{}
        }
        let route=if self.to_unicode{TextRoute::BrokenCmap}else{TextRoute::MissingMap};
        ("�".into(), if self.cid{bytes.len().min(2)}else{1}, route)
    }
}

pub(crate) struct Glyph {
    pub bbox_pt:Rect,
    pub text:String,
    pub font:String,
    pub math:bool,
    pub code_hex:String,
    pub has_to_unicode:bool,
    pub stream_index:usize,
    pub route:TextRoute,
}
pub(crate) struct Word {
    pub bbox_pt:Rect,
    pub text:String,
    pub font:String,
    pub glyphs:Vec<Glyph>,
    pub route:TextRoute,
}
pub(crate) struct Line {pub id:String,pub bbox_pt:Rect,pub text:String,pub words:Vec<Word>,pub route:TextRoute}
pub(crate) struct Page {pub page:u32,pub width_pt:f64,pub height_pt:f64,pub lines:Vec<Line>,pub route:TextRoute,pub images:Vec<Rect>,pub cmap_warnings:Vec<(String,usize)>,pub print_to_pdf:bool,pub horizontal_rules:Vec<Rect>,pub extract_ms:f64}

#[derive(Clone)]
struct State{
    transform:Matrix,font:Vec<u8>, size:f64,space:f64,charspace:f64,scale:f64,rise:f64,leading:f64,
}
impl Default for State{
    fn default()->Self{Self{transform:ID,font:vec![],size:0.,space:0.,charspace:0.,scale:1.,rise:0.,leading:0.}}
}
fn decode_page(doc:&Document,id:lopdf::ObjectId,g:&Geometry,remaining:usize)->Result<(Vec<Glyph>,Vec<Rect>,Vec<(String,usize)>,Vec<Rect>)>{
    let bytes=doc.get_page_content(id)?;
    if bytes.len()>STREAM_LIMIT{return Err("Nội dung trang vượt giới hạn.".into());}
    let ops=Content::decode(&bytes)?.operations;
    if ops.len()>OP_LIMIT{return Err("Quá nhiều lệnh nội dung PDF.".into());}
    let fonts=doc.get_page_fonts(id)?;
    let (direct, inherited)=doc.get_page_resources(id)?;
    let xobjects:Vec<_>=direct.into_iter().chain(inherited.iter().filter_map(|&id|doc.get_dictionary(id).ok()))
        .filter_map(|resource|pdf_dict(doc,resource,b"XObject")).collect();
    let mut images=Vec::new();
    let mut cached=BTreeMap::new();
    let mut s=State::default();
    let mut stack=vec![];
    let (mut tm,mut lm)=(ID,ID);
    let mut active=false;
    let mut glyphs=vec![];
    let mut attempts=0usize;
    let mut horizontal_rules=vec![];
    let mut candidate_rules=vec![];
    let mut pen=None;
    let is_rule=|r:&Rect|(5. ..=90.).contains(&(r[2]-r[0]))&&(0.05..=1.6).contains(&(r[3]-r[1]));
    for op in ops{
        let a=&op.operands;
        let n=|i:usize|a.get(i).and_then(number);
        match op.operator.as_str(){
            "q"=>{if stack.len()>=64{return Err("Quá nhiều lớp trạng thái PDF.".into());} stack.push(s.clone());}
            "Q"=>{if let Some(old)=stack.pop(){s=old;}}
            "cm"=>{if let Some(m)=numbers(a){s.transform=multiply(s.transform,m);}}
            "re"=>{
                pen=None;
                if candidate_rules.len()<24{
                    if let Some([x,y,w,h])=numbers(a){
                        let box_=g.bbox(shift(s.transform,x,y),w,0.,h);
                        if let Some(r)=box_.filter(is_rule){candidate_rules.push(r);}
                    }
                }
            }
            "m"=>{pen=numbers::<2>(a);}
            "l"=>{
                if let Some([x,y])=numbers::<2>(a){
                    if let Some([x0,y0])=pen{
                        if (y-y0).abs()<0.04&&candidate_rules.len()<24{
                            if let Some(r)=g.bbox(shift(s.transform,x0,y0),x-x0,-0.25,0.25).filter(is_rule){
                                candidate_rules.push(r);
                            }
                        }
                    }
                    pen=Some([x,y]);
                }
            }
            "S"|"s"|"f"|"F"|"f*"|"B"|"B*"|"b"|"b*"=>{
                let room=256usize.saturating_sub(horizontal_rules.len());
                horizontal_rules.extend(candidate_rules.drain(..).take(room));
                pen=None;
            }
            "n"|"c"|"v"|"y"=>{candidate_rules.clear();pen=None;}
            "Do"=>{
                let obj=a.first().and_then(|o|o.as_name().ok())
                    .and_then(|key|xobjects.iter().find_map(|d|d.get_deref(key,doc).ok()))
                    .and_then(|o|o.as_stream().ok());
                if obj.is_some_and(|o|pdf_name(&o.dict,b"Subtype")==Some(b"Image")){
                    if let Some(rect)=g.bbox(s.transform,1.,0.,1.){
                        if images.len()>=200{return Err("Quá nhiều ảnh trên một trang PDF.".into());}
                        images.push(rect);
                    }
                }
            }
            "BT"=>{tm=ID;lm=ID;active=true;}
            "ET"=>active=false,
            "Tf"=>{if let Some((name,size))=a.first().and_then(|x|x.as_name().ok()).zip(n(1)){s.font=name.to_vec();s.size=size;}}
            "Ts"=>{if let Some(v)=n(0){s.rise=v;}}
            "Tw"=>{if let Some(v)=n(0){s.space=v;}}
            "Tc"=>{if let Some(v)=n(0){s.charspace=v;}}
            "Tz"=>{if let Some(v)=n(0){s.scale=v/100.;}}
            "TL"=>{if let Some(v)=n(0){s.leading=v;}}
            "Tm"=>{if let Some(m)=numbers(a){lm=m;tm=m;}}
            "Td"|"TD"=>{if let Some([x,y])=numbers(a){if op.operator=="TD"{s.leading=-y;}lm=shift(lm,x,y);tm=lm;}}
            "T*"=>{lm=shift(lm,0.,-s.leading);tm=lm;}
            "Tj"|"TJ"|"'"|"\"" if active=>{
                if op.operator=="\""{if let Some(x)=n(0){s.space=x;}if let Some(x)=n(1){s.charspace=x;}}
                if matches!(op.operator.as_str(),"'"|"\""){lm=shift(lm,0.,-s.leading);tm=lm;}
                let Some(arg)=a.last()else{continue;};
                let Some(f)=cached.entry(s.font.clone()).or_insert_with(||fonts.get(&s.font).map(|d|Font::from_pdf(doc,d)))else{continue;};
                let items=arg.as_array().map(|a|a.as_slice()).unwrap_or_else(|_|std::slice::from_ref(arg));
                let mut pending_vni:Option<(u8,usize)>=None;
                for item in items{
                    if let Some(v)=number(item){
                        // Adjacent TJ fragments may split a VNI pair. A
                        // substantial kerning move is not evidence of a pair.
                        if v.abs()>120. {pending_vni=None;}
                        tm=shift(tm,-v*s.size*s.scale/1000.,0.);
                        continue;
                    }
                    let Ok(mut bytes)=item.as_str()else{continue;};
                    while !bytes.is_empty(){
                        if attempts >= GLYPH_LIMIT || glyphs.len()>=remaining{return Err("Quá nhiều glyph để soát.".into());}
                        attempts += 1;
                        let (text,len,route)=f.next(bytes);
                        let code=&bytes[..len];
                        bytes=&bytes[len..];
                        let idx=code.iter().fold(0,|n,&v|n*256+u32::from(v));
                        let width=f.widths.get(&idx).copied().unwrap_or(f.default_width)*s.size*s.scale/1000.;
                        // Combining glyphs can have zero advance yet still occupy visual space.
                        let box_width=if width.abs()<0.001{s.size*s.scale*0.18}else{width};
                        if let Some(bbox_pt)=g.bbox(multiply(s.transform,tm),box_width,s.rise+f.descent*s.size,s.rise+f.ascent*s.size){
                            if glyphs.len()>=remaining{return Err("Quá nhiều glyph để soát.".into());}
                            let code_hex:String=code.iter().map(|x|format!("{x:02x}")).collect();
                            let vni=f.legacy==Some(LegacyFont::Vni);
                            let pair=pending_vni.take().and_then(|(first,index)|{
                                LegacyFont::vni_pair(first,code[0]).map(|ch|(ch,index))
                            });
                            if vni {
                                if let Some((ch,index))=pair{
                                    let last:&mut Glyph=&mut glyphs[index];
                                    last.text=ch.to_string();
                                    last.code_hex.push_str(&code_hex);
                                    // Keep the base box: zero-advance overlay
                                    // geometry is not a separate word. The
                                    // PDF widths below still apply per byte.
                                }else{
                                    let index=glyphs.len();
                                    glyphs.push(Glyph{bbox_pt,text,font:f.name.clone(),math:f.math,code_hex,has_to_unicode:false,stream_index:attempts-1,route});
                                    pending_vni=Some((code[0],index));
                                }
                            }else{
                                glyphs.push(Glyph{bbox_pt,text,font:f.name.clone(),math:f.math,code_hex,has_to_unicode:f.to_unicode,stream_index:attempts-1,route});
                            }
                        }else{pending_vni=None;}
                        let space=if code==b" "{s.space}else{0.};
                        tm=shift(tm,width+(space+s.charspace)*s.scale,0.);
                    }
                }
            }
            _=>{}
        }
    }
    let mut warnings=BTreeMap::new();
    for (alias,font) in cached {
        if let Some(f)=font {
            if let Some(cmap)=&f.cmap {
                if cmap.warnings>0 {
                    let inline=if f.cmap_ref.is_none(){Some(alias)}else{None};
                    warnings.insert((f.name,f.cmap_ref,inline),cmap.warnings);
                }
            }
        }
    }
    Ok((glyphs,images,warnings.into_iter().map(|((font,_,_),count)|(font,count)).collect(),horizontal_rules))
}
fn mid(b:Rect)->f64{(b[1]+b[3])/2.}
fn height(b:Rect)->f64{b[3]-b[1]}
fn make_line(items:Vec<Glyph>)->Option<Line>{
    let mut words:Vec<Word>=vec![];
    let mut space=false;
    for glyph in items{
        if glyph.text.chars().all(char::is_whitespace){space=true;continue;}
        if let Some(w)=words.last_mut(){
            if !space && glyph.bbox_pt[0]-w.bbox_pt[2]<=0.19*height(glyph.bbox_pt){
                w.text.push_str(&glyph.text);
                w.bbox_pt=union(w.bbox_pt,glyph.bbox_pt);
                w.route=w.route.merge(glyph.route);
                w.glyphs.push(glyph);
                continue;
            }
        }
        space=false;
        words.push(Word{text:glyph.text.clone(),font:glyph.font.clone(),bbox_pt:glyph.bbox_pt,route:glyph.route,glyphs:vec![glyph]});
    }
    let bbox_pt=words.iter().map(|w|w.bbox_pt).reduce(union)?;
    let text=words.iter().map(|w|w.text.as_str()).collect::<Vec<_>>().join(" ");
    let route=words.iter().map(|w|w.route).reduce(TextRoute::merge)?;
    let route=if route==TextRoute::Simple && suspicious_simple_text(&words) {
        TextRoute::Suspicious
    }else{route};
    Some(Line{id:String::new(),bbox_pt,text,words,route})
}
// Look only at text from an explicit simple code page, not a valid
// ToUnicode run. This is a flag, never a guessed conversion. The repeated
// mixed-case signature avoids flagging a single ordinary word or acronym.
fn suspicious_simple_text(words:&[Word])->bool{
    let entirely_unverified=|w:&&Word|w.glyphs.iter().all(|g|g.route==TextRoute::Simple);
    let mut mixed_words=0;
    for word in words.iter().filter(entirely_unverified){
        if ["áº","á»","â€","ï»¿"].iter().any(|mark|word.text.contains(mark)){
            return true;
        }
        let chars:Vec<_>=word.text.chars().collect();
        if chars.windows(3).any(|t|t[0].is_lowercase() && t[1].is_uppercase()
            && !t[1].is_ascii() && (t[2].is_lowercase() || t[2].is_ascii_punctuation())){
            mixed_words+=1;
            if mixed_words>=2{return true;}
        }
    }
    false
}
fn reading_order(mut glyphs:Vec<Glyph>, page:u32, w:f64)->Result<Vec<Line>>{
    glyphs.sort_by(|a,b|mid(a.bbox_pt).total_cmp(&mid(b.bbox_pt)));
    let mut groups:Vec<(Rect,Vec<Glyph>)>=vec![];
    for glyph in glyphs{
        if let Some((b,row))=groups.last_mut(){
            if (mid(glyph.bbox_pt)-mid(*b)).abs()<=height(*b).min(height(glyph.bbox_pt))*0.37{
                *b=union(*b,glyph.bbox_pt);row.push(glyph);continue;
            }
        }
        groups.push((glyph.bbox_pt,vec![glyph]));
    }
    let mut lines=vec![];
    for (b,mut row) in groups{
        row.sort_by(|a,b|a.bbox_pt[0].total_cmp(&b.bbox_pt[0]));
        let mut current:Vec<Glyph>=vec![];
        for glyph in row{
            if current.last().is_some_and(|x|glyph.bbox_pt[0]-x.bbox_pt[2]>(height(b)*2.1).max(w*0.04)){
                if let Some(line)=make_line(std::mem::take(&mut current)){lines.push(line);}
            }
            current.push(glyph);
        }
        if let Some(line)=make_line(current){lines.push(line);}
    }
    if lines.len()>crate::MAX_ROWS{return Err("Quá nhiều dòng trên trang.".into());}
    let mut candidate=(0,0.);
    for p in 38..=62{
        let cut=w*f64::from(p)/100.;
        let left:Vec<_>=lines.iter().filter(|x|x.bbox_pt[2]<cut-w*0.018).collect();
        let right:Vec<_>=lines.iter().filter(|x|x.bbox_pt[0]>cut+w*0.018).collect();
        let n=left.iter().filter(|l|right.iter().any(|r|(mid(l.bbox_pt)-mid(r.bbox_pt)).abs()<=height(l.bbox_pt)*1.8)).count();
        if n>candidate.0 && left.len()>=2 && right.len()>=2{candidate=(n,cut);}
    }
    if candidate.0>=2{
        let mut ordered=vec![];
        let mut left=vec![];
        let mut right=vec![];
        for line in lines{
            if line.bbox_pt[2]<candidate.1-w*0.012{left.push(line);}
            else if line.bbox_pt[0]>candidate.1+w*0.012{right.push(line);}
            else{ordered.append(&mut left);ordered.append(&mut right);ordered.push(line);}
        }
        ordered.append(&mut left);ordered.append(&mut right);lines=ordered;
    }
    for (i,line) in lines.iter_mut().enumerate(){line.id=format!("p{page:04}-text-{:04}",i+1);}
    Ok(lines)
}
fn open_pdf(path:&Path)->Result<(Document,String)>{
    let bytes=read_bounded(path,FILE_LIMIT).map_err(|_|"Không đọc được PDF hoặc PDF vượt 64 MiB.")?;
    let source_sha = format!("{:x}", sha2::Sha256::digest(&bytes));
    let doc=Document::load_mem(&bytes).map_err(|_|"Không đọc được cấu trúc PDF.")?;
    if doc.is_encrypted(){return Err("Không hỗ trợ trích PDF được mã hóa.".into());}
    Ok((doc,source_sha))
}
pub(crate) fn read(path:&Path)->Result<(Vec<Page>,String)>{
    let (doc,source_sha)=open_pdf(path)?;
    let print_to_pdf=doc.trailer.get_deref(b"Info",&doc).ok().and_then(|p|p.as_dict().ok())
        .is_some_and(|info|[b"Producer".as_slice(),b"Creator".as_slice()].iter().any(|key| {
            let Some(raw)=info.get_deref(key,&doc).ok().and_then(|v|v.as_str().ok())else{return false;};
            let text=if let Some(bytes)=raw.strip_prefix(&[0xfe,0xff]){
                String::from_utf16_lossy(&bytes.chunks_exact(2)
                    .map(|u|u16::from_be_bytes([u[0],u[1]])).collect::<Vec<_>>())
            }else{String::from_utf8_lossy(raw).into_owned()};
            let text=text.to_ascii_lowercase();
            text.contains("microsoft")&&text.contains("print to pdf")
        }));
    let mut pages=vec![];
    let mut remaining=GLYPH_LIMIT;
    for (page,id) in doc.get_pages(){
        let page_start=std::time::Instant::now();
        if pages.len()>=PAGE_LIMIT{return Err("PDF vượt giới hạn 200 trang.".into());}
        let geom=Geometry::new(&doc,id).ok_or("Khung trang hoặc góc xoay PDF không hợp lệ.")?;
        let (glyphs,images,cmap_warnings,horizontal_rules)=decode_page(&doc,id,&geom,remaining).map_err(|_|"Không đọc được lớp chữ hoặc trang vượt giới hạn xử lý.")?;
        remaining-=glyphs.len();
        let lines=reading_order(glyphs,page,geom.width)?;
        let route=lines.iter().map(|l|l.route).reduce(TextRoute::merge).unwrap_or(TextRoute::MissingLayer);
        pages.push(Page{page,width_pt:geom.width,height_pt:geom.height,lines,route,images,cmap_warnings,print_to_pdf,horizontal_rules,extract_ms:page_start.elapsed().as_secs_f64()*1000.});
    }
    Ok((pages,source_sha))
}
pub(crate) fn plain_dev(input:&Path)->Result<()>{
    let (doc,_)=open_pdf(input)?;
    let pages=doc.get_pages();
    if pages.len()>PAGE_LIMIT{return Err("PDF vượt giới hạn 200 trang.".into());}
    let rows:Vec<_>=pages.keys().map(|n|match doc.extract_text(&[*n]){
        Ok(text)=>json!({"page":n,"text":text}),
        Err(_)=>json!({"page":n,"error":"Không trích được lớp chữ."}),
    }).collect();
    println!("{}",json!({"pages":rows}));
    Ok(())
}
pub(crate) fn extract(input:&Path,out:&Path)->Result<()>{let (pages,sha)=read(input)?;write_output(&pages,&sha,out)}
pub(crate) const PRINT_NOTE:&str="PDF tạo bằng Microsoft Print to PDF. Nên dùng «Lưu dưới dạng PDF» trong Word để giữ lớp chữ và ánh xạ công thức.";
pub(crate) fn review_note(pages:&[Page])->Option<&'static str>{
    pages.iter().any(|p|p.print_to_pdf).then_some(PRINT_NOTE)
}
fn masked_text<'a>(g:&'a Glyph,masks:&[Rect])->&'a str{
    let x=(g.bbox_pt[0]+g.bbox_pt[2])/2.;
    let y=mid(g.bbox_pt);
    if g.route==TextRoute::UnknownSymbol ||
        (g.math && masks.iter().any(|b|x>=b[0]&&x<=b[2]&&y>=b[1]&&y<=b[3])) {""} else {&g.text}
}
fn word_text(w:&Word,masks:&[Rect])->String{
    w.glyphs.iter().map(|g|masked_text(g,masks)).collect()
}
fn line_text(l:&Line,masks:&[Rect])->String{
    if masks.is_empty()&&!l.words.iter().flat_map(|w|&w.glyphs).any(|g|g.route==TextRoute::UnknownSymbol){return l.text.clone();}
    l.words.iter().map(|w|word_text(w,masks)).filter(|t|!t.is_empty()).collect::<Vec<_>>().join(" ")
}
fn formula_masks(p:&Page)->Vec<Rect>{
    #[cfg(windows)]
    {crate::pdf_route::withheld_formula_boxes(p)}
    #[cfg(not(windows))]
    {let _=p;Vec::new()}
}
pub(crate) fn write_output(pages:&[Page],source_sha:&str,out:&Path)->Result<()>{
    let row_hash=|key:&str|format!("{:x}",sha2::Sha256::digest(format!("{source_sha}:{key}").as_bytes()));
    let mut rows=vec![];
    let mut predictions=BTreeMap::new();
    for p in pages{
        if p.lines.is_empty(){
            let key=format!("p{:04}-text-blank",p.page);
            rows.push(json!({"id":key,"kind":"text","hash":row_hash(&key),"raw":null,"png":null,"informational":true,
                "source":p.route.source(),"routing_reason":p.route.reason(),
                "sourceLabel":format!("Trang {} · {}",p.page,p.route.reason())}));
        }
        let masks=formula_masks(p);
        for l in &p.lines{
            let visible=line_text(l,&masks);
            let unknown=l.words.iter().flat_map(|w|&w.glyphs).any(|g|g.route==TextRoute::UnknownSymbol);
            if rows.len()>=crate::MAX_ROWS || l.text.len()>16384{return Err("Quá nhiều dòng hoặc dòng quá dài để soát.".into());}
            if !visible.is_empty(){predictions.insert(l.id.clone(),visible.clone());}
            let pending=l.route.source()=="ocr-text"||visible.is_empty();
            rows.push(json!({"id":l.id,"kind":"text","hash":row_hash(&l.id),"raw":(!pending).then_some(visible.as_str()),
                "png":null,"informational":pending,"source":l.route.source(),"routing_reason":l.route.reason(),
                "unknownSymbol":unknown&&visible.is_empty(),
                "sourceLabel":format!("Trang {} · {} {}Mở PDF nguồn để đối chiếu.",p.page,l.route.reason(),if unknown{"Ký hiệu chưa rõ. "}else{""})}));
        }
    }
    if rows.is_empty()||rows.len()>crate::MAX_ROWS{return Err("Không có trang hoặc quá nhiều dòng để soát.".into());}
    let predictions=serde_json::to_vec_pretty(&predictions)?;
    if predictions.len()>crate::MAX_JSON as usize{return Err("Bản nháp quá lớn.".into());}
    fs::create_dir(out).map_err(|_|"Hãy dùng thư mục kết quả mới, chưa tồn tại.")?;
    fn put(path:&Path,bytes:&[u8])->Result<()>{
        let mut file=fs::OpenOptions::new().create_new(true).write(true).open(path)?;
        file.write_all(bytes)?;
        file.sync_all()?;
        Ok(())
    }
    put(&out.join("predictions.json"),&predictions)?;
    let structured=pages.iter().map(page_structure).collect::<Vec<_>>();
    put(&out.join("layout.json"),&serde_json::to_vec_pretty(&json!({"schema":1,"units":"pt-top-left","source_sha256":source_sha,"pages":structured}))?)?;
    crate::write_review_page(&out.join("review.html"),json!({"demo":false,"rows":rows,"pdfTextReview":true,"pdfSourceNote":review_note(pages)}))?;
    Ok(())
}


pub(crate) fn page_structure(p:&Page)->serde_json::Value{
        let masks=formula_masks(p);
        let lines=p.lines.iter().map(|l|{
            let words=l.words.iter().map(|w|{
                let glyphs=w.glyphs.iter().map(|g|json!({"bbox_pt":g.bbox_pt,"text":masked_text(g,&masks),"font":g.font,"math_font":g.math,
                    "code_hex":g.code_hex,"has_to_unicode":g.has_to_unicode,"stream_index":g.stream_index,
                    "source":g.route.source(),"routing_reason":g.route.reason()})).collect::<Vec<_>>();
                json!({"bbox_pt":w.bbox_pt,"text":word_text(w,&masks),"font":w.font,"glyphs":glyphs,
                    "source":w.route.source(),"routing_reason":w.route.reason()})
            }).collect::<Vec<_>>();
            json!({"id":l.id,"bbox_pt":l.bbox_pt,"text":line_text(l,&masks),"words":words,
                "source":l.route.source(),"routing_reason":l.route.reason(),
                "status":if l.route.source()=="ocr-text"{"pending-ocr"}else{"ready-text"}})
        }).collect::<Vec<_>>();
        json!({"page":p.page,"width_pt":p.width_pt,"height_pt":p.height_pt,"lines":lines,"print_to_pdf":p.print_to_pdf,
                "source":p.route.source(),"routing_reason":p.route.reason(),
            "cmap_warnings":p.cmap_warnings.iter().map(|(font,entries)|json!({
                "font":font,"entries":entries,"reason":"Bỏ mục ToUnicode không hợp lệ; giữ các mục đọc được."
            })).collect::<Vec<_>>()})
}

#[cfg(test)]
mod tests {
    use super::*;

    fn item(text: &str, x: f64, y: f64) -> Glyph {
        Glyph{bbox_pt:[x,y,x+text.len() as f64*5.,y+10.],text:text.into(),
            font:"DevFont".into(),math:false,code_hex:"41".into(),has_to_unicode:true,stream_index:0,route:TextRoute::Native}
    }
    #[test]
    fn preserves_all_visible_glyphs_despite_six_bad_entries() {
        let path=Path::new(env!("CARGO_MANIFEST_DIR")).join("tests/fixtures/r5-six-malformed-ranges.pdf");
        let (pages,_)=read(&path).unwrap();
        assert_eq!(pages.len(),1);
        assert_eq!(pages[0].lines.iter().map(|l|l.text.as_str()).collect::<Vec<_>>(),
            ["Van ban thu nghiem CMap."]);
        assert_eq!(pages[0].route,TextRoute::Native);
        assert_eq!(pages[0].cmap_warnings.iter().map(|(_,n)|n).sum::<usize>(),6);
    }

    #[test]
    fn adobe_symbol_only_decodes_the_published_bullet_byte() {
        assert_eq!(adobe_symbol(0xb7),Some('•'));
        for value in 0..=255 { if value!=0xb7 {assert_eq!(adobe_symbol(value),None);} }
        let d=Document::new();
        let mut font=Dictionary::new();
        font.set("Subtype",Object::Name(b"Type1".to_vec()));
        font.set("BaseFont",Object::Name(b"Symbol".to_vec()));
        assert_eq!(Font::from_pdf(&d,&font).next(&[0xb7]).0,"•");
        font.set("Encoding",Object::Name(b"WinAnsiEncoding".to_vec()));
        assert_eq!(Font::from_pdf(&d,&font).next(&[0xb7]).2,TextRoute::UnknownSymbol);
        font.set("BaseFont",Object::Name(b"Wingdings".to_vec()));
        assert_eq!(Font::from_pdf(&d,&font).next(&[0xb7]).2,TextRoute::UnknownSymbol);
    }
    #[test]
    fn masks_only_math_and_unknown_symbols_not_adjacent_good_text() {
        let mask=[[0.,0.,100.,20.]];
        let word=item("good",0.,2.);
        let mut symbol=item("�",1.,2.);
        symbol.route=TextRoute::UnknownSymbol;
        let mut math=item("7",2.,2.);
        math.math=true;
        assert_eq!(masked_text(&word,&mask),"good");
        assert_eq!(masked_text(&symbol,&[]),"");
        assert_eq!(masked_text(&math,&mask),"");
    }
    #[test]
    fn normal_page_flip_and_rotate() {
        let mut geom=Geometry{media:[10.,20.,610.,820.],rotate:0,width:600.,height:800.};
        assert_eq!(geom.bbox(shift(ID,35.,90.),10.,-2.,8.),Some([25.,722.,35.,732.]));
        geom.rotate=90;geom.width=800.;geom.height=600.;
        assert_eq!(geom.bbox(shift(ID,35.,90.),10.,-2.,8.),Some([68.,25.,78.,35.]));
    }
    #[test]
    fn interleaved_columns_read_column_then_column() {
        let items=vec![item("Left first",50.,40.), item("Right first",320.,40.),
            item("Left second",50.,58.), item("Right second",320.,58.)];
        let actual=reading_order(items,8,620.).unwrap();
        assert_eq!(actual.iter().map(|l|l.text.as_str()).collect::<Vec<_>>(),
                   ["Left first","Left second","Right first","Right second"]);
        assert_eq!(actual[0].id,"p0008-text-0001");
    }
    #[test]
    fn same_baseline_number_in_a_second_font_is_not_silently_removed() {
        // R5 Word prints the note reference on the same baseline and at
        // the same nominal size as prose. The visible glyph remains data.
        let mut marker=item("1",110.,40.);
        marker.font="SeparateFont".into();
        let lines=reading_order(vec![item("Condition.",60.,40.),marker],1,612.).unwrap();
        assert_eq!(lines.len(),1);
        assert_eq!(lines[0].text,"Condition.1");
        assert_eq!(lines[0].words.iter().flat_map(|w|&w.glyphs).last().unwrap().font,"SeparateFont");
    }
    #[test]
    fn one_column_stays_top_to_bottom() {
        let items=vec![item("Last line",55.,100.),item("First line",70.,20.)];
        let lines=reading_order(items,1,600.).unwrap();
        assert_eq!(lines.iter().map(|l|l.text.as_str()).collect::<Vec<_>>(),
                   ["First line","Last line"]);
    }
}
