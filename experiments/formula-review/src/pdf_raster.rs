//! 144 dpi fixed-scale, top-left PDF point rasterization in the opt-in lab.
use crate::{pdf_route::Rect, Result};
use image::{DynamicImage, ImageFormat, ImageReader, RgbImage};
use std::{io::Cursor, os::windows::ffi::OsStrExt, path::Path};
use windows::{
    core::HSTRING,
    Data::Pdf::{PdfDocument, PdfPageRenderOptions},
    Graphics::Imaging::BitmapEncoder,
    Storage::{StorageFile, Streams::{DataReader, InMemoryRandomAccessStream}},
    Win32::System::WinRT::{RoInitialize, RoUninitialize, RO_INIT_MULTITHREADED},
};
pub const DPI: u32 = 144;
struct Com;
impl Drop for Com {
    fn drop(&mut self) { unsafe { RoUninitialize(); } }
}
pub struct Renderer { doc: PdfDocument, _com: Com }
impl Renderer {
    pub fn open(path: &Path) -> Result<Self> {
        unsafe { RoInitialize(RO_INIT_MULTITHREADED)?; }
        let com=Com;
        let path=std::path::absolute(path)?;
        let path=HSTRING::from_wide(&path.as_os_str().encode_wide().collect::<Vec<_>>())?;
        let file=StorageFile::GetFileFromPathAsync(&path)?.get()?;
        let doc=PdfDocument::LoadFromFileAsync(&file)?.get()?;
        if doc.IsPasswordProtected()? {return Err("Không hỗ trợ raster PDF có mật khẩu.".into());}
        Ok(Self{doc,_com:com})
    }
    pub fn page(&self, n:u32, w_pt:f64, h_pt:f64)->Result<RgbImage>{
        if n==0 || n>self.doc.PageCount()? {return Err("Số trang raster không hợp lệ.".into());}
        let target=|dim:f64|(dim*f64::from(DPI)/72.).round() as u32;
        let (w,h)=(target(w_pt),target(h_pt));
        if w==0||h==0||w.max(h)>3500||w.saturating_mul(h)>8_000_000{
            return Err("Trang vượt giới hạn kích thước raster ở 144 dpi.".into());
        }
        let page=self.doc.GetPage(n-1)?;
        let size=page.Size()?;
        let ratio=f64::from(size.Width)/f64::from(size.Height);
        if !ratio.is_finite()|| (ratio/(w_pt/h_pt)-1.).abs()>0.02{
            return Err("Kích thước trang giữa bộ trích chữ và Windows.Data.Pdf không khớp.".into());
        }
        // Windows may apply device scaling despite an explicit destination; normalize to our fixed DPI.
        let o=PdfPageRenderOptions::new()?;
        o.SetDestinationWidth(w)?;
        o.SetDestinationHeight(h)?;
        o.SetBitmapEncoderId(BitmapEncoder::PngEncoderId()?)?;
        let s=InMemoryRandomAccessStream::new()?;
        page.RenderWithOptionsToStreamAsync(&s,&o)?.get()?;
        let length=s.Size()?;
        if length==0||length>32<<20 {return Err("Ảnh trang Windows vượt giới hạn.".into());}
        let r=DataReader::CreateDataReader(&s.GetInputStreamAt(0)?)?;
        let n=r.LoadAsync(length as u32)?.get()?;
        if u64::from(n)!=length {return Err("Ảnh trang Windows không đầy đủ.".into());}
        let mut bytes=vec![0; n as usize];
        r.ReadBytes(&mut bytes)?;
        let mut reader=ImageReader::with_format(Cursor::new(bytes),ImageFormat::Png);
        let mut limits=image::Limits::default();
        limits.max_image_width=Some(8192);
        limits.max_image_height=Some(8192);
        limits.max_alloc=Some(128<<20);
        reader.limits(limits);
        let image=reader.decode()?.to_rgb8();
        Ok(if image.width()==w&&image.height()==h{image}else{
            image::imageops::resize(&image,w,h,image::imageops::FilterType::Triangle)
        })
    }
}
pub fn crop(img:&RgbImage,page:Rect,b:Rect)->Result<(Vec<u8>, Rect)>{
    let w=f64::from(img.width());
    let h=f64::from(img.height());
    let (pw,ph)=(page[2],page[3]);
    let x0=(b[0]*w/pw).floor().clamp(0.,w);
    let x1=(b[2]*w/pw).ceil().clamp(0.,w);
    let y0=(b[1]*h/ph).floor().clamp(0.,h);
    let y1=(b[3]*h/ph).ceil().clamp(0.,h);
    if !(x0<x1&&y0<y1){return Err("Khung ảnh cắt rỗng.".into());}
    let region=image::imageops::crop_imm(img,x0 as u32,y0 as u32,(x1-x0) as u32,(y1-y0) as u32).to_image();
    let mut output=Cursor::new(Vec::new());
    DynamicImage::ImageRgb8(region).write_to(&mut output,ImageFormat::Png)?;
    let bytes=output.into_inner();
    if bytes.len()>crate::MAX_PNG as usize {return Err("Ảnh vùng vượt 2 MiB; chọn PDF ít trang hoặc nhẹ hơn.".into());}
    Ok((bytes,[x0*pw/w,y0*ph/h,x1*pw/w,y1*ph/h]))
}

/// Conservative vertical whitespace projection, restricted to the body.
/// Header and footer stay separate so their lines are not split across columns.
pub(crate) fn scan_columns(img:&RgbImage,page:Rect)->Option<Vec<Rect>>{
    let (w,h)=img.dimensions();
    if w<300||h<400{return None;}
    let (y0,y1)=(h*14/100,h*90/100);
    let (x0,x1)=(w*35/100,w*65/100);
    let dark=|x,y|img.get_pixel(x,y).0.iter().map(|&v|u16::from(v)).sum::<u16>()<450;
    // Refuse to split if either fixed body seam crosses visible ink.
    if [y0,y1].iter().any(|&edge| (edge-1..=edge+1).any(|row|
        (w/12..w-w/12).filter(|&x|dark(x,row)).take(8).count()>=8)){return None;}
    let low=(y1-y0)/150;
    let mut best=(0,0);
    let mut start=x0;
    for x in x0..=x1{
        if x==x1||(y0..y1).filter(|&y|dark(x,y)).take(low as usize+1).count()>low as usize{
            if x-start>best.1-best.0{best=(start,x);}
            start=x+1;
        }
    }
    if best.1-best.0<w*3/100||best.1-best.0>=w/4{return None;}
    let cut=(best.0+best.1)/2;
    let rows=(y0..y1).filter(|&y|{
        (w/12..best.0).filter(|&x|dark(x,y)).take(8).count()>=8&&
        (best.1..w-w/12).filter(|&x|dark(x,y)).take(8).count()>=8
    }).take((h/30) as usize).count();
    if rows<(h/30) as usize{return None;}
    let x=page[2]*f64::from(cut)/f64::from(w);
    let y=|v|page[3]*f64::from(v)/f64::from(h);
    let mut result=vec![];
    let ink=|a,b|(a..b).step_by(2).any(|v|(w/12..w-w/12).step_by(2).filter(|&x|dark(x,v)).take(8).count()>=8);
    if ink(0,y0){result.push([0.,0.,page[2],y(y0)]);}
    result.push([0.,y(y0),x,y(y1)]);
    result.push([x,y(y0),page[2],y(y1)]);
    if ink(y1,h){result.push([0.,y(y1),page[2],page[3]]);}
    Some(result)
}

#[cfg(test)]
mod scan_tests{
    use super::*;
    use image::Rgb;
    #[test]
    fn only_splits_a_sustained_two_column_gutter(){
        let mut columns=RgbImage::from_pixel(800,1000,Rgb([245;3]));
        let mut single=columns.clone();
        for y in (160..850).step_by(32){
            for dy in 0..9{
                for x in (74..352).chain(443..723){columns.put_pixel(x,y+dy,Rgb([25;3]));}
                for x in 74..690{single.put_pixel(x,y+dy,Rgb([25;3]));}
            }
        }
        let page=[0.,0.,400.,500.];
        let r=scan_columns(&columns,page).unwrap();
        assert_eq!(r.len(),2);
        assert_eq!(r[0][2],r[1][0]);
        assert!(scan_columns(&single,page).is_none());
    }
}
