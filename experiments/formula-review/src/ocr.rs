use super::{generate_review, kind, read_bounded, valid_png, Result, MAX_PNG, MAX_ROWS};
use serde_json::json;
use std::{
    env, fs, io::Write, path::{Path, PathBuf}, process::{Command, Stdio},
    thread, time::{Duration, Instant},
};

pub fn text(input: &Path, output: &Path, scan: bool, suggestions: bool) -> Result<()> {
    text_job(input,output,scan,suggestions,false)
}
#[cfg(windows)]
pub(crate) fn text_with_layout(input:&Path,output:&Path)->Result<()>{
    text_job(input,output,true,false,true)
}
fn text_job(input:&Path,output:&Path,scan:bool,suggestions:bool,layout:bool)->Result<()>{
    // Deliberately use only a trusted co-installed executable and script. No PATH or shell.
    let engine = env::current_exe()?.parent().ok_or("No executable directory")?.join("ocr");
    let node = engine.join("node.exe");
    let runner = engine.join("run.cjs");
    if !node.is_file() || !runner.is_file() {
        return Err("Missing offline OCR sidecar. Extract the full Windows OCR package.".into());
    }
    #[cfg(not(windows))]
    if scan {return Err("--scan requires Windows".into());}
    let mut sources: Vec<(String, PathBuf)> = Vec::new();
    if input.is_dir() {
        for item in fs::read_dir(input)? {
            let item = item?;
            let path = item.path();
            let Some(id) = path.file_stem().and_then(|x| x.to_str()) else {continue};
            if path.extension().and_then(|x| x.to_str()) == Some("png") && kind(id) == Some("text") {
                if !item.file_type()?.is_file() || id.len()>128 ||
                    !id.bytes().all(|x| x.is_ascii_alphanumeric()||b"-_".contains(&x)) {
                    return Err("Invalid text crop in directory".into());
                }
                sources.push((id.to_owned(), path));
                if sources.len() > MAX_ROWS { return Err("Too many crops".into()); }
            }
        }
    } else {
        sources.push(("manual-text-01".into(), input.to_owned()));
    }
    if sources.is_empty() { return Err("No text crops named *-text-*.png".into()); }
    sources.sort_by(|a,b| a.0.cmp(&b.0));
    let mut bytes = Vec::with_capacity(sources.len());
    let mut total = 0;
    for (id,path) in sources {
        let data = read_bounded(&path, MAX_PNG)?;
        total += data.len();
        if !valid_png(&data) || total > (32<<20) { return Err(format!("Invalid or oversized PNG at {id}").into()); }
        bytes.push((id,data));
    }
    // Never overwrite an existing review or user file. A failed run may leave a partial new directory.
    fs::create_dir(output)?;
    let output = output.canonicalize()?;
    let crops = output.join("crops");
    fs::create_dir(&crops)?;
    let manifest = output.join("inputs.json");
    let predictions = output.join("predictions.json");
    let mut items = Vec::new();
    for (id,data) in bytes {
        let png = crops.join(format!("{id}.png"));
        fs::OpenOptions::new().write(true).create_new(true).open(&png)?.write_all(&data)?;
        items.push(json!({"id":id,"file":png}));
    }
    #[cfg(windows)]
    let scaled = if scan {
        let start=Instant::now();
        let root=output.join("scan-rasters");
        fs::create_dir(&root)?;
        let mut ids=Vec::with_capacity(items.len());
        let mut total=0;
        {
            // Keep each scratch image sequentially bounded; release GDI+ before starting Node.
            let gdip=super::resize::Session::start()?;
            for item in &mut items {
                let id=item["id"].as_str().ok_or("Missing crop ID")?.to_owned();
                let name=format!("{id}.png");
                let target=root.join(&name);
                gdip.scale(&crops.join(&name),&target)?;
                let len=fs::metadata(&target)?.len();
                total+=len;
                if len>(8<<20) || total>(32<<20) {return Err("Enlarged scan rasters exceed scratch storage limit".into());}
                *item=json!({"id":id,"file":target});
                ids.push(name);
            }
        }
        println!("Scan interpolation 1.5x elapsed: {:.3} s",start.elapsed().as_secs_f64());
        Some((root,ids))
    } else {None};
    fs::OpenOptions::new().write(true).create_new(true).open(&manifest)?.write_all(&serde_json::to_vec(&items)?)?;
    let start = Instant::now();
    let mut cmd = Command::new(node);
    cmd.arg(runner).arg(&manifest).arg(&predictions)
        .stdin(Stdio::null()).stdout(Stdio::null()).stderr(if layout { Stdio::null() } else { Stdio::inherit() })
        .env_remove("NODE_OPTIONS").env_remove("NODE_PATH").env("GON_PDF_SCALE", if scan {"1.5"} else {"1"});
    if suggestions { cmd.arg("--suggestions"); } else if layout { cmd.arg("--layout-boxes"); }
    let mut child = cmd.spawn()?;
    let status = loop {
        if let Some(status) = child.try_wait()? { break status; }
        if start.elapsed() > Duration::from_secs(300) {
            let _ = child.kill();
            let _ = child.wait();
            return Err("OCR timed out; retry with fewer crops and a new output directory".into());
        }
        thread::sleep(Duration::from_millis(25));
    };
    fs::remove_file(manifest)?;
    #[cfg(windows)]
    if let Some((dir,files))=scaled {
        for name in files {fs::remove_file(dir.join(name))?;}
        fs::remove_dir(dir)?;
    }
    if !status.success() { return Err(format!("OCR failed ({status})").into()); }
    println!("OCR subprocess elapsed: {:.3} s", start.elapsed().as_secs_f64());
    if layout {return Ok(());}
    let page = output.join("review.html");
    let review_meta = output.join("review-meta.json");
    generate_review(&predictions,&crops,&page,false,true,suggestions.then_some(review_meta.as_path()))?;
    println!("Open {}",page.display());
    Ok(())
}
