fn main() {
    match pdf_tools_desktop::jobs(std::env::args_os().skip(1).collect()) {
        Ok(result) => { if !result.is_empty() { println!("{result}"); } }
        Err(error) => { eprintln!("{error:#}"); std::process::exit(1); }
    }
}