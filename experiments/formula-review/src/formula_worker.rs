//! Optional, offline +M formula recognition. The public command never loads ORT.
use crate::{formula_codec, Result};
use ort::{session::Session, value::Tensor};
use serde_json::json;
use sha2::{Digest,Sha256};
use std::{collections::BTreeMap, ffi::{c_void, OsStr}, fs::{self, File, OpenOptions},
    io::{Read, Write}, os::windows::fs::{MetadataExt, OpenOptionsExt}, path::{Path, PathBuf},
    process::{Command, Stdio}, time::{Duration, Instant}};

const DLL_SHA: &str = "348c3d29d6995eee37e3451825eaddb7ea7400be3afda6ca2286b12bc775f042";
const FP32_SHA: &str = "1cad8bae0dc02c17bfb9a56221dba5f26c205180f8b798f0c22fba05e623e94b";
const INT8_SHA: &str = "e7b3430185f01b293b3aca3ef7bfcbf38a325406ed5493f35aa4f0141a061464";
const VOCAB_SHA: &str = "2c5eefd1921bcf78e8947a2d37ba689dfd98c78d2c10795014abf5b54dfd3dd0";
const LICENSE_SHA: &str = "c250d6278f0b47a6439fb7592b08b58a55eb9f535aa49a1db63211c3f982b674";
const NOTICES_SHA: &str = "bf8073fd6a112ac2a656bb60799652127e881689e51d37ad20df446cd5188b2d";
const PACK: &str = "formula-plusm-pack";
const MIN_RAM: u64 = 2 * 1024 * 1024 * 1024;
const MAX_PEAK: usize = (16 * 1024 * 1024 * 1024u64 / 10) as usize;
const MAX_CROPS: usize = 200;
const MAX_WARM: Duration = Duration::from_secs(3);
const FILE_SHARE_READ: u32 = 1;
const FILE_ATTRIBUTE_REPARSE_POINT: u32 = 0x400;
const FILE_FLAG_OPEN_REPARSE_POINT: u32 = 0x00200000;
const FILE_FLAG_BACKUP_SEMANTICS: u32 = 0x02000000;
const LOAD_LIBRARY_SEARCH_SYSTEM32: u32 = 0x800;

#[repr(C)]
struct MemoryStatus {
    length:u32, load:u32, total_phys:u64, avail_phys:u64, total_page:u64, avail_page:u64,
    total_virtual:u64, avail_virtual:u64, avail_extended:u64,
}

#[repr(C)]
struct Counters {
    cb:u32, page_faults:u32, peak_working_set:usize, working_set:usize, peak_quota_paged:usize,
    quota_paged:usize, peak_quota_nonpaged:usize, quota_nonpaged:usize, pagefile:usize,
    peak_pagefile:usize,
}

#[link(name="kernel32")]
extern "system" {
    fn GlobalMemoryStatusEx(status:*mut MemoryStatus)->i32;
    fn GetCurrentProcess()->*mut c_void;
    fn K32GetProcessMemoryInfo(process:*mut c_void,counters:*mut Counters,size:u32)->i32;
    fn SetDefaultDllDirectories(flags:u32)->i32;
}

fn available_memory()->Result<u64>{
    let mut status:MemoryStatus=unsafe {std::mem::zeroed()};
    status.length=std::mem::size_of::<MemoryStatus>() as u32;
    if unsafe {GlobalMemoryStatusEx(&mut status)}==0 {
        return Err("Không kiểm tra được RAM vật lý; không chạy chế độ công thức.".into());
    }
    require_memory(status.avail_phys)?;
    Ok(status.avail_phys)
}
fn require_memory(n:u64)->Result<()> {
    if n<MIN_RAM {return Err(format!("Chế độ công thức cần ít nhất 2 GiB RAM vật lý trống; hiện có {} MiB. Đóng bớt ứng dụng rồi thử lại.",n>>20).into());}
    Ok(())
}
fn peak()->Result<usize> {
    let mut counters:Counters=unsafe {std::mem::zeroed()};
    counters.cb=std::mem::size_of::<Counters>() as u32;
    let size=counters.cb;
    if unsafe {K32GetProcessMemoryInfo(GetCurrentProcess(),&mut counters,size)}==0{
        return Err("Không đo được RAM đỉnh của tiến trình công thức.".into());
    }
    Ok(counters.peak_working_set)
}

#[derive(Clone,Copy)]
struct Variant(&'static str,&'static str,u64,&'static str);
fn variant(name:&OsStr)->Result<Variant> {
    match name.to_str(){
        Some("fp32")=>Ok(Variant("fp32","plusm-fp32.onnx",720_108_668,FP32_SHA)),
        Some("int8")=>Ok(Variant("int8","plusm-int8.onnx",540_052_676,INT8_SHA)),
        _=>Err("Chọn đúng mô hình công thức +M: fp32 hoặc int8.".into()),
    }
}

fn locked(path:&Path,directory:bool)->Result<File> {
    let flags=FILE_FLAG_OPEN_REPARSE_POINT | if directory {FILE_FLAG_BACKUP_SEMANTICS} else {0};
    let file=OpenOptions::new().read(true).share_mode(FILE_SHARE_READ).custom_flags(flags)
        .open(path).map_err(|_|"Không mở được tệp/thư mục công thức ở chế độ chỉ đọc cố định.")?;
    let m=file.metadata()?;
    if m.file_attributes()&FILE_ATTRIBUTE_REPARSE_POINT!=0||
        (directory&&!m.is_dir())||(!directory&&!m.is_file()) {
        return Err("Gói công thức không chấp nhận liên kết, reparse point hoặc kiểu tệp sai.".into());
    }
    Ok(file)
}
fn verify(mut file:&File,name:&str,bytes:u64,hash:&str,capture:bool)->Result<Option<Vec<u8>>> {
    if file.metadata()?.len()!=bytes{return Err(format!("Sai kích thước gói công thức: {name}. Hãy đặt lại tệp đúng phiên bản.").into());}
    let mut sha=Sha256::new();
    let mut buf=vec![0u8;128<<10];
    let mut data=capture.then(Vec::new);
    loop {
        let n=file.read(&mut buf)?;
        if n==0{break;}
        sha.update(&buf[..n]);
        if let Some(d)=&mut data{d.extend_from_slice(&buf[..n]);}
    }
    if format!("{:x}",sha.finalize())!=hash{
        return Err(format!("Sai mã SHA-256 của {name}. Không nạp gói công thức.").into());
    }
    Ok(data)
}

fn absolute_output(output:&Path)->Result<PathBuf>{
    let name=output.file_name().ok_or("Đường dẫn kết quả không hợp lệ.")?;
    let abs=std::path::absolute(output)?;
    let path=abs.parent().ok_or("Thiếu thư mục kết quả.")?.canonicalize()?.join(name);
    if path.extension()!=Some(OsStr::new("json")) || path.exists(){
        return Err("Dùng tên tệp JSON kết quả mới, chưa tồn tại.".into());
    }
    Ok(path)
}
fn crops(input:&Path)->Result<Vec<(String,PathBuf)>>{
    let mut out=BTreeMap::new();
    let mut total=0u64;
    for entry in fs::read_dir(input)? {
        let entry=entry?;
        let p=entry.path();
        if p.extension()!=Some(OsStr::new("png")){continue;}
        let kind=entry.file_type()?;
        if !kind.is_file()||entry.metadata()?.file_attributes()&FILE_ATTRIBUTE_REPARSE_POINT!=0{
            return Err("Vùng PNG phải là tệp thông thường, không được là liên kết.".into());
        }
        let len=entry.metadata()?.len();
        total=total.saturating_add(len);
        if len>crate::MAX_PNG || total>32<<20 {
            return Err("Vùng PNG vượt 2 MiB hoặc cả đợt vượt 32 MiB.".into());
        }
        let id=p.file_stem().and_then(OsStr::to_str).ok_or("Tên vùng PNG không hợp lệ.")?;
        if id.is_empty()||id.len()>128||!id.bytes().all(|b|b.is_ascii_alphanumeric()||b"-_".contains(&b)){
            return Err("Tên vùng PNG chỉ dùng chữ/số ASCII, dấu gạch ngang hoặc gạch dưới.".into());
        }
        if out.len()>=MAX_CROPS || out.insert(id.to_owned(),p).is_some(){
            return Err("Quá 200 vùng PNG hoặc trùng tên vùng.".into());
        }
    }
    if out.is_empty(){return Err("Không có vùng PNG công thức để chạy.".into());}
    Ok(out.into_iter().collect())
}

pub(crate) fn run(model:&OsStr,input:&Path,out:&Path)->Result<()>{
    let m=variant(model)?;
    let output=absolute_output(out)?;
    let input=input.canonicalize()?;
    let n=crops(&input)?.len();
    available_memory()?;
    let exe=std::env::current_exe()?.canonicalize()?;
    let mut child=Command::new(exe).arg("__formula-plusm-worker").arg(m.0).arg(input).arg(output)
        .env_remove("ORT_DYLIB_PATH").env("ORT_DISABLE_TELEMETRY","1")
        .stdin(Stdio::null()).spawn()?;
    let timeout=Duration::from_secs(60 + n as u64 * 3);
    let start=Instant::now();
    loop{
        if let Some(status)=child.try_wait()? {
            if status.success(){return Ok(());}
            return Err("Tiến trình công thức đã dừng; đọc lỗi ở dòng trên.".into());
        }
        if start.elapsed()>timeout {
            let _=child.kill();
            let _=child.wait();
            return Err("Tiến trình công thức vượt thời gian cho phép.".into());
        }
        std::thread::sleep(Duration::from_millis(20));
    }
}

pub(crate) fn worker(model:&OsStr,input:&Path,out:&Path)->Result<()>{
    let m=variant(model)?;
    let out=absolute_output(out)?;
    let images=crops(&input.canonicalize()?)?;
    let exe=std::env::current_exe()?.canonicalize()?;
    let dir=exe.parent().ok_or("Không xác định được thư mục của EXE.")?.join(PACK);
    // Hold handles with no write/delete sharing until all ORT model work ends.
    let _dir=locked(&dir,true)?;
    let dll=dir.join("onnxruntime.dll");
    let graph=dir.join(m.1);
    let check=Instant::now();
    let dll_file=locked(&dll,false)?;
    verify(&dll_file,"onnxruntime.dll",20_602_168,DLL_SHA,false)?;
    let graph_file=locked(&graph,false)?;
    let vocab_file=locked(&dir.join("vocab.json"),false)?;
    let license=locked(&dir.join("LICENSE"),false)?;
    let notices=locked(&dir.join("ThirdPartyNotices.txt"),false)?;
    verify(&graph_file,m.1,m.2,m.3,false)?;
    verify(&license,"LICENSE",1094,LICENSE_SHA,false)?;
    verify(&notices,"ThirdPartyNotices.txt",341_120,NOTICES_SHA,false)?;
    let vocab=formula_codec::Vocab::from_bytes(&verify(&vocab_file,"vocab.json",523_939,VOCAB_SHA,true)?
        .ok_or("Không đọc được từ điển công thức.")?)?;
    let verify_ms=ms(check.elapsed());
    let available=available_memory()?;
    // Restrict dependency lookup in this isolated process. The primary DLL is
    // loaded by absolute verified path; any dependency must come from System32.
    if unsafe {SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_SYSTEM32)}==0{
        return Err("Không khóa được đường tìm DLL hệ thống; không nạp ONNX Runtime.".into());
    }
    std::env::set_var("ORT_DISABLE_TELEMETRY","1");
    let init=Instant::now();
    let env=ort::init_from(&dll).map_err(|_|"Không mở được DLL ONNX Runtime đã xác minh.")?
        .with_telemetry(false).build().map_err(|_|"Không khởi tạo được ONNX Runtime.")?;
    let mut session=Session::builder(&env)?.with_intra_threads(2)?.with_inter_threads(1)?
        .commit_from_file(&graph).map_err(|_|"Không nạp được mô hình +M đã xác minh.")?;
    let init_ms=ms(init.elapsed());
    let mut predictions=BTreeMap::new();
    let mut tokens=BTreeMap::new();
    let mut crop_hashes=BTreeMap::new();
    let mut samples=Vec::new();
    let mut limit=(peak()?>MAX_PEAK).then_some("RAM đỉnh vượt 1,6 GiB khi nạp mô hình.");
    for (id,png) in images{
        if limit.is_some(){break;}
        let start=Instant::now();
        let _png=locked(&png,false)?;
        let bytes=crate::read_bounded(&png,crate::MAX_PNG)?;
        let hash=format!("{:x}",Sha256::digest(&bytes));
        let pixels=formula_codec::prepare_png(&bytes)?;
        if pixels.len()!=384*384 || pixels.iter().any(|x|!x.is_finite()){
            return Err("Tensor vùng PNG không đúng kích thước hoặc chứa số không hợp lệ.".into());
        }
        let array=Tensor::from_array(([1,1,384,384],pixels))?;
        let prepare=start.elapsed();
        let t=Instant::now();
        let output=session.run(ort::inputs![array]).map_err(|_|"ONNX Runtime không đọc được vùng công thức.")?;
        if output.len()!=1{return Err("Số đầu ra ONNX không đúng.".into());}
        let (_,native)=output[0].try_extract_tensor::<i64>()?;
        if native.is_empty()||native.len()>4096{return Err("Số token công thức ngoài giới hạn.".into());}
        let inferred=t.elapsed();
        let t=Instant::now();
        let latex=formula_codec::decode(native,&vocab)?;
        let decoded=t.elapsed();
        let elapsed=start.elapsed();
        let used=peak()?;
        if elapsed>MAX_WARM{limit=Some("Một vùng vượt 3 giây sau khi nạp mô hình.");}
        if used>MAX_PEAK{limit=Some("RAM đỉnh vượt 1,6 GiB khi nhận dạng.");}
        samples.push(json!({"id":id,"prepare_ms":ms(prepare),"infer_ms":ms(inferred),
            "decode_ms":ms(decoded),"total_ms":ms(elapsed),"peak_working_set_bytes":used}));
        predictions.insert(id.clone(),latex);
        crop_hashes.insert(id.clone(),hash);
        tokens.insert(id,native.to_vec());
    }
    let final_peak=peak()?;
    if final_peak>MAX_PEAK{limit=Some("RAM đỉnh tiến trình công thức vượt 1,6 GiB.");}
    let result=json!({"variant":m.0,"dll_sha256":DLL_SHA,"model_sha256":m.3,"vocab_sha256":VOCAB_SHA,
        "verify_ms":verify_ms,"init_ms":init_ms,"startup_ram_bytes":available,
        "peak_working_set_bytes":final_peak,"budget_ok":limit.is_none(),"budget_failure":limit,
        "samples":samples,"tokens":tokens,"predictions":predictions,"crop_sha256":crop_hashes});
    let mut file=OpenOptions::new().write(true).create_new(true).open(out)?;
    serde_json::to_writer_pretty(&mut file,&result)?;
    file.write_all(b"\n")?;
    file.sync_all()?;
    if let Some(limit)=limit{return Err(limit.into());}
    Ok(())
}
fn ms(t:Duration)->f64 {t.as_secs_f64()*1000.}

#[cfg(test)]
mod tests{
    use super::*;
    #[test] fn exact_memory_boundary(){
        assert!(require_memory(MIN_RAM-1).is_err());
        assert!(require_memory(MIN_RAM).is_ok());
    }
    #[test] fn rejects_unapproved_variants(){
        assert!(variant(OsStr::new("s")).is_err());
        assert!(variant(OsStr::new("../fp32")).is_err());
        assert_eq!(variant(OsStr::new("int8")).unwrap().3,INT8_SHA);
    }
    #[test] fn refuses_same_size_wrong_hash(){
        let exe=std::env::current_exe().unwrap();
        let mut f=File::open(exe).unwrap();
        let n=f.metadata().unwrap().len();
        assert!(verify(&mut f,"test",n,DLL_SHA,false).unwrap_err().to_string().contains("SHA-256"));
    }
}
