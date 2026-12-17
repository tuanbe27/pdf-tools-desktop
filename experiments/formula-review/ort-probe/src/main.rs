//! Cổng đo CPU thử nghiệm. Chỉ nhận tensor dev đã được chuẩn bị offline.
#[cfg(all(feature = "formula-ort", windows))]
mod probe {
    use ort::{session::Session, value::Tensor};
    use serde_json::json;
    use std::collections::BTreeMap;
    use std::error::Error;
    use std::fs::{self, OpenOptions};
    use std::io::{Read, Write};
    use std::path::{Path, PathBuf};
    use std::time::Instant;

    const N: usize = 384 * 384;
    type Result<T> = std::result::Result<T, Box<dyn Error>>;

    #[repr(C)]
    struct Counters {
        cb: u32, page_faults: u32, peak_working_set: usize, working_set: usize,
        peak_quota_paged: usize, quota_paged: usize, peak_quota_nonpaged: usize,
        quota_nonpaged: usize, pagefile: usize, peak_pagefile: usize,
    }

    #[link(name = "kernel32")]
    extern "system" {
        fn GetCurrentProcess() -> *mut std::ffi::c_void;
        fn K32GetProcessMemoryInfo(process: *mut std::ffi::c_void, counters: *mut Counters, size: u32) -> i32;
    }

    fn peak_working_set() -> Result<usize> {
        let mut counters: Counters = unsafe { std::mem::zeroed() };
        let size = std::mem::size_of::<Counters>() as u32;
        counters.cb = size;
        if unsafe { K32GetProcessMemoryInfo(GetCurrentProcess(), &mut counters, size) } == 0 {
            return Err(std::io::Error::last_os_error().into());
        }
        Ok(counters.peak_working_set)
    }

    fn read_tensor(path: &Path) -> Result<Vec<f32>> {
        let mut bytes = Vec::with_capacity(N * 4);
        fs::File::open(path)?.take((N * 4 + 1) as u64).read_to_end(&mut bytes)?;
        if bytes.len() != N * 4 {
            return Err("Tensor phải chứa đúng 384 × 384 số f32 little-endian.".into());
        }
        let values: Vec<f32> = bytes.chunks_exact(4).map(|c| f32::from_le_bytes([c[0],c[1],c[2],c[3]])).collect();
        if !values.iter().all(|x| x.is_finite() && (-10.0..=10.0).contains(x)) {
            return Err("Tensor có giá trị ngoài miền ảnh chuẩn hóa.".into());
        }
        Ok(values)
    }

    fn local_file(path: PathBuf) -> Result<PathBuf> {
        let info = fs::symlink_metadata(&path)?;
        if !info.file_type().is_file() {
            return Err("Tài nguyên phải là tệp cục bộ thông thường.".into());
        }
        Ok(path)
    }

    pub fn run() -> Result<()> {
        let mut args = std::env::args_os().skip(1);
        if args.next().as_deref() != Some(std::ffi::OsStr::new("--bench-dev-ort")) {
            return Err("Dùng --bench-dev-ort MODEL INPUT_TENSORS NEW_OUTPUT.json; đây chỉ là công cụ đo thử nghiệm.".into());
        }
        let model = args.next().and_then(|s| s.into_string().ok()).ok_or("Thiếu mã model.")?;
        if !["s-fp32","s-fp16","s-int8","plusm-fp32","plusm-fp16","plusm-int8"].contains(&model.as_str()) {
            return Err("Mã model không có trong danh sách thử nghiệm.".into());
        }
        let inputs = PathBuf::from(args.next().ok_or("Thiếu thư mục tensor.")?);
        let output = PathBuf::from(args.next().ok_or("Thiếu đường dẫn kết quả mới.")?);
        if args.next().is_some() || output.exists() {
            return Err("Thừa đối số hoặc đường dẫn kết quả đã tồn tại.".into());
        }
        let exe = std::env::current_exe()?;
        let fixed = exe.parent().ok_or("Không xác định thư mục EXE.")?.join("formula-runtime").canonicalize()?;
        let dll = local_file(fixed.join("onnxruntime.dll"))?;
        let model_path = local_file(fixed.join(format!("{model}.onnx")))?;
        // V1.32 reads this before allocating the telemetry provider during initialization.
        // This command has not started any threads at this point.
        std::env::set_var("ORT_DISABLE_TELEMETRY", "1");
        let t = Instant::now();
        let env = ort::init_from(dll)?.with_telemetry(false).build()?;
        let mut session = Session::builder(&env)?
            .with_intra_threads(2)?.with_inter_threads(1)?.commit_from_file(model_path)?;
        let init_ms = t.elapsed().as_secs_f64() * 1000.0;

        let mut crops: Vec<_> = fs::read_dir(inputs)?.collect::<std::result::Result<_,_>>()?;
        crops.sort_by_key(|entry| entry.file_name());
        let mut samples = Vec::new();
        let mut outputs = BTreeMap::new();
        for entry in crops {
            let p = entry.path();
            if p.extension().and_then(|s|s.to_str()) != Some("f32") { continue; }
            let key = p.file_stem().and_then(|s|s.to_str()).ok_or("Tên tensor không hợp lệ.")?;
            if key.len() > 80 || !key.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-')
                || samples.len() >= 128 {
                return Err("Vượt giới hạn ca đo hoặc tên tensor không hợp lệ.".into());
            }
            let t_row = Instant::now();
            let array = Tensor::from_array(([1,1,384,384], read_tensor(&local_file(p.clone())?)?))?;
            let inference = Instant::now();
            let pred = session.run(ort::inputs![array])?;
            let (_, tokens) = pred[0].try_extract_tensor::<i64>()?;
            if tokens.is_empty() || tokens.len() > 4096 {
                return Err("Đầu ra mã token ngoài giới hạn thử nghiệm.".into());
            }
            let inference_ms = inference.elapsed().as_secs_f64()*1000.0;
            let elapsed = t_row.elapsed().as_secs_f64()*1000.0;
            samples.push(json!({"id":key,"inference_ms":inference_ms,"total_ms":elapsed}));
            outputs.insert(key.to_string(),tokens.to_vec());
        }
        if samples.is_empty() { return Err("Không có tensor .f32 để đo.".into()); }
        let mut destination = OpenOptions::new().create_new(true).write(true).open(output)?;
        serde_json::to_writer_pretty(&mut destination,&json!({"model":model,"init_ms":init_ms,"os":"windows","threads":2,"peak_working_set_bytes":peak_working_set()?,"samples":samples,"tokens":outputs}))?;
        destination.write_all(b"\n")?;
        Ok(())
    }
}

fn main() {
    #[cfg(all(feature = "formula-ort", windows))]
    if let Err(err) = probe::run() { eprintln!("{err}"); std::process::exit(1); }
    #[cfg(not(all(feature = "formula-ort", windows)))]
    { eprintln!("Chỉ có trên Windows khi bật feature formula-ort."); std::process::exit(1); }
}
