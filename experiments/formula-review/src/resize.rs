//! Optional Windows scan preprocessing via system GDI+, the System.Drawing backend.
use super::Result;
use std::{ffi::c_void, mem, os::windows::ffi::OsStrExt, path::Path, ptr};

type Handle = *mut c_void;

#[repr(C)]
struct Startup {
    version: u32,
    debug_callback: *const c_void,
    no_background_thread: i32,
    no_external_codecs: i32,
}
#[repr(C)]
struct Guid {
    data1: u32, data2: u16, data3: u16, data4: [u8;8],
}

#[link(name="gdiplus", kind="raw-dylib")]
extern "system" {
    fn GdiplusStartup(token: *mut usize, input: *const Startup, output: *mut c_void) -> i32;
    fn GdiplusShutdown(token: usize);
    fn GdipDisposeImage(source: Handle) -> i32;
    fn GdipCreateBitmapFromFile(path: *const u16, image: *mut Handle) -> i32;
    fn GdipGetImageWidth(image: Handle, width: *mut u32) -> i32;
    fn GdipGetImageHeight(image: Handle, height: *mut u32) -> i32;
    fn GdipCreateBitmapFromScan0(width: i32, height: i32, stride: i32, format: i32, scan0: *mut u8, image: *mut Handle) -> i32;
    fn GdipGetImageGraphicsContext(image: Handle, graphics: *mut Handle) -> i32;
    fn GdipDeleteGraphics(graphics: Handle) -> i32;
    fn GdipGraphicsClear(graphics: Handle, color: u32) -> i32;
    fn GdipSetInterpolationMode(graphics: Handle, mode: i32) -> i32;
    fn GdipDrawImageRectI(graphics: Handle, image: Handle, x:i32,y:i32,width:i32,height:i32) -> i32;
    fn GdipSaveImageToFile(image: Handle, path: *const u16, clsid: *const Guid, params: *const c_void) -> i32;
}

fn status(code: i32, name: &str) -> Result<()> {
    if code == 0 { Ok(()) } else { Err(format!("{name}: GDI+ status {code}").into()) }
}
fn wide(p: &Path) -> Vec<u16> {p.as_os_str().encode_wide().chain([0]).collect()}

pub struct Session(usize);
struct Image(Handle);
struct Graphics(Handle);
impl Drop for Session {
    fn drop(&mut self) {unsafe { GdiplusShutdown(self.0) }}
}
impl Drop for Image {
    fn drop(&mut self) {unsafe { GdipDisposeImage(self.0); }}
}
impl Drop for Graphics {
    fn drop(&mut self) {unsafe { GdipDeleteGraphics(self.0); }}
}

fn enlarged(width:u32,height:u32) -> Result<(i32,i32)> {
    // Match Math.Round to nearest, with .5 ties to the even integer.
    fn dimension(value:u32)->Option<u32>{
        let n=value.checked_mul(3)?;
        let floor=n/2;
        Some(floor + ((n & 1) & (floor & 1)))
    }
    let (w,h)=(dimension(width).ok_or("Width overflow")?,dimension(height).ok_or("Height overflow")?);
    if w==0 || h==0 || w.saturating_mul(h)>8_000_000 {
        return Err("Scan enlargement would exceed 8 million pixels. Crop a smaller region.".into());
    }
    Ok((w as i32,h as i32))
}
impl Session {
    pub fn start()->Result<Self>{
        let mut token=0;
        let settings=Startup{version:1,debug_callback:ptr::null(),no_background_thread:0,no_external_codecs:1};
        // Rust fields use the C ABI of GdiplusStartupInput. Null output is valid with the background thread enabled.
        debug_assert_eq!(mem::size_of::<Startup>(),24);
        unsafe { status(GdiplusStartup(&mut token,&settings,ptr::null_mut()),"Start GDI+")?; }
        Ok(Self(token))
    }
    /// Only reads an already size-checked PNG in the new job directory, writing to
    /// a new path selected by the caller. All GDI+ handles die before the session.
    pub fn scale(&self, input:&Path, output:&Path)->Result<()>{
        if output.exists(){return Err("Scan output already exists".into())}
        const PNG_ENCODER:Guid=Guid{data1:0x557cf406,data2:0x1a04,data3:0x11d3,data4:[0x9a,0x73,0x00,0x00,0xf8,0x1e,0xf3,0x2e]};
        const PIXEL_FORMAT_32BPP_ARGB:i32=0x26200a;
        const HIGH_QUALITY_BICUBIC:i32=7;
        let input=wide(input);
        let output=wide(output);
        // The Win32 API only borrows UTF-16 paths for each get/save call. The native
        // image object owns the decoded pixels and is destroyed before returning.
        unsafe {
            let mut src=ptr::null_mut();
            status(GdipCreateBitmapFromFile(input.as_ptr(),&mut src),"Read PNG for scan")?;
            let src=Image(src);
            let (mut width,mut height)=(0,0);
            status(GdipGetImageWidth(src.0,&mut width),"Read width")?;
            status(GdipGetImageHeight(src.0,&mut height),"Read height")?;
            let (w,h)=enlarged(width,height)?;
            let mut dst=ptr::null_mut();
            status(GdipCreateBitmapFromScan0(w,h,0,PIXEL_FORMAT_32BPP_ARGB,ptr::null_mut(),&mut dst),"Allocate scan raster")?;
            let dst=Image(dst);
            let mut gfx=ptr::null_mut();
            status(GdipGetImageGraphicsContext(dst.0,&mut gfx),"Open scan raster")?;
            let gfx=Graphics(gfx);
            status(GdipGraphicsClear(gfx.0,0xFFFFFFFF),"Clear scan raster")?;
            status(GdipSetInterpolationMode(gfx.0,HIGH_QUALITY_BICUBIC),"Set bicubic interpolation")?;
            status(GdipDrawImageRectI(gfx.0,src.0,0,0,w,h),"Enlarge scan")?;
            drop(gfx);
            status(GdipSaveImageToFile(dst.0,output.as_ptr(),&PNG_ENCODER,ptr::null()),"Save scan raster")?;
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test] fn size_checks(){
        assert_eq!(enlarged(101,200).unwrap(),(152,300));
        assert_eq!(enlarged(103,200).unwrap(),(154,300));
        assert!(enlarged(0,2).is_err());
        assert!(enlarged(3000,2000).is_err());
        assert!(enlarged(u32::MAX,2).is_err());
    }
}
