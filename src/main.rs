#![windows_subsystem = "windows"]

use anyhow::{anyhow, bail, ensure, Context, Result};
use eframe::egui::{self, Color32, RichText};
use rfd::FileDialog;
use std::{
    ffi::OsString,
    fs,
    os::windows::process::CommandExt,
    path::{Path, PathBuf},
    process::{Command, Stdio},
    sync::{mpsc, atomic::{AtomicUsize, Ordering}},
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};

struct Scratch(PathBuf);
impl Scratch {
    fn new() -> Result<Self> {
        static N: AtomicUsize = AtomicUsize::new(0);
        let ticks = SystemTime::now().duration_since(UNIX_EPOCH)?.as_nanos();
        let path = std::env::temp_dir().join(format!("pdf-tools-{}-{ticks}-{}", std::process::id(), N.fetch_add(1, Ordering::Relaxed)));
        fs::create_dir(&path)?;
        Ok(Self(path))
    }
}
impl Drop for Scratch {
    fn drop(&mut self) {
        let _ = fs::remove_file(self.0.join("preview.png"));
        let _ = fs::remove_dir(&self.0);
    }
}
fn work(args: Vec<OsString>) -> Result<String> {
    let executable = std::env::current_exe()?.with_file_name("pdf-tools-cli.exe");
    ensure!(executable.is_file(), "Thiếu pdf-tools-cli.exe; hãy giải nén toàn bộ bộ cài.");
    let mut c = Command::new(executable).args(args)
        .stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::piped())
        .creation_flags(0x08000000).spawn()?;
    let start = Instant::now();
    loop {
        if c.try_wait()?.is_some() { break; }
        if start.elapsed() > Duration::from_secs(80) {
            let _ = c.kill();
            let _ = c.wait();
            bail!("Xử lý quá 80 giây. Hãy thử với ít trang hơn.");
        }
        std::thread::sleep(Duration::from_millis(45));
    }
    let o = c.wait_with_output()?;
    let msg = String::from_utf8_lossy(&o.stderr).trim().to_string();
    ensure!(o.status.success(), "{}", if msg.is_empty() { "Không xử lý được tệp." } else { &msg });
    Ok(String::from_utf8_lossy(&o.stdout).trim().to_string())
}
fn render(path: &Path, number: u32) -> Result<egui::ColorImage> {
    let temp = Scratch::new()?;
    let f = temp.0.join("preview.png");
    work(vec!["render".into(), path.into(), f.clone().into(), number.to_string().into(), "1750".into(), "png".into()])?;
    let data = fs::read(f)?;
    let image = image::load_from_memory_with_format(&data, image::ImageFormat::Png)?.into_rgba8();
    let size = [image.width() as usize, image.height() as usize];
    Ok(egui::ColorImage::from_rgba_unmultiplied(size, &image))
}
#[derive(Clone, Copy)]
struct Page { n: u32, turns: u8 }
enum Event {
    Open(PathBuf, usize, egui::ColorImage),
    Preview(egui::ColorImage),
    Saved(PathBuf),
}
#[derive(Default)]
struct Viewer {
    src: Option<PathBuf>, pages: Vec<Page>, position: usize, texture: Option<egui::TextureHandle>,
    zoom: f32, pending: Option<mpsc::Receiver<Result<Event>>>, notice: String, error: bool,
    edit: bool, confirm_edit: bool, confirm_merge: bool,
}
impl Viewer {
    fn start<F>(&mut self, ctx: &egui::Context, text: &str, f: F)
    where F: FnOnce() -> Result<Event> + Send + 'static {
        if self.pending.is_some() { return; }
        let (tx, rx) = mpsc::channel();
        self.pending = Some(rx);
        self.notice = text.to_string();
        self.error = false;
        let ctx = ctx.clone();
        std::thread::spawn(move || { let _ = tx.send(f()); ctx.request_repaint(); });
    }
    fn load(&mut self, ctx: &egui::Context, path: PathBuf) {
        self.start(ctx, "Đang mở PDF…", move || {
            let count = work(vec!["count".into(), path.clone().into()])?.parse::<usize>().context("Không nhận được số trang")?;
            let img = render(&path, 1)?;
            Ok(Event::Open(path, count, img))
        });
    }
    fn select(&mut self, ctx: &egui::Context, index: usize) {
        if self.pending.is_some() || index >= self.pages.len() || self.position == index { return; }
        let Some(path) = self.src.clone() else { return; };
        let old = self.position;
        self.position = index;
        let page = self.pages[index].n;
        if self.pages[old].n == page { return; }
        self.texture = None;
        self.start(ctx, "Đang mở trang…", move || Ok(Event::Preview(render(&path, page)?)));
    }
    fn refresh(&mut self, ctx: &egui::Context) {
        let Some(path) = self.src.clone() else { return; };
        let n = self.pages[self.position].n;
        self.texture = None;
        self.start(ctx, "Đang mở trang…", move || Ok(Event::Preview(render(&path, n)?)));
    }
    fn run_save(&mut self, ctx: &egui::Context, output: PathBuf, args: Vec<OsString>) {
        self.start(ctx, "Đang lưu bản mới…", move || { work(args)?; Ok(Event::Saved(output)) });
    }
    fn photos(&mut self, ctx: &egui::Context) {
        let Some(files) = FileDialog::new().add_filter("Ảnh JPG, PNG", &["jpg","jpeg","png"]).pick_files() else { return; };
        let Some(output) = FileDialog::new().add_filter("PDF", &["pdf"]).set_file_name("anh-ghep.pdf").save_file() else { return; };
        let mut args = vec!["photos".into(), output.clone().into()];
        args.extend(files.into_iter().map(OsString::from));
        self.run_save(ctx, output, args);
    }
    fn merge(&mut self, ctx: &egui::Context) {
        let Some(files) = FileDialog::new().add_filter("PDF", &["pdf"]).pick_files() else { return; };
        let Some(output) = FileDialog::new().add_filter("PDF", &["pdf"]).set_file_name("pdf-da-ghep.pdf").save_file() else { return; };
        let mut args = vec!["merge".into(), output.clone().into()];
        args.extend(files.into_iter().map(OsString::from));
        self.run_save(ctx, output, args);
    }
    fn save_pdf(&mut self, ctx: &egui::Context) {
        let Some(src) = self.src.clone() else { return; };
        let Some(output) = FileDialog::new().add_filter("PDF", &["pdf"]).set_file_name("ban-moi.pdf").save_file() else { return; };
        let list = self.pages.iter().map(|p| format!("{}:{}", p.n, p.turns)).collect::<Vec<_>>().join(",");
        self.run_save(ctx, output.clone(), vec!["edit".into(), src.into(), output.into(), list.into()]);
    }
    fn export_image(&mut self, ctx: &egui::Context, jpeg: bool) {
        let Some(src) = self.src.clone() else { return; };
        let p = self.pages[self.position];
        let ext = if jpeg { "jpg" } else { "png" };
        let Some(path) = FileDialog::new().add_filter(ext.to_uppercase(), &[ext]).set_file_name(format!("trang-{}.{ext}", self.position + 1)).save_file() else { return; };
        self.start(ctx, "Đang xuất ảnh…", move || {
            if p.turns == 0 {
                work(vec!["render".into(), src.into(), path.clone().into(), p.n.to_string().into(), "2300".into(), ext.into()])?;
            } else {
                work(vec!["render-rotated".into(), src.into(), path.clone().into(), p.n.to_string().into(), "2300".into(), ext.into(), p.turns.to_string().into()])?;
            }
            Ok(Event::Saved(path))
        });
    }
    fn receive(&mut self, ctx: &egui::Context) {
        let Some(rx) = &self.pending else { return; };
        let result = match rx.try_recv() {
            Ok(result) => result,
            Err(mpsc::TryRecvError::Empty) => return,
            Err(_) => Err(anyhow!("Tiến trình xử lý đã dừng.")),
        };
        self.pending = None;
        match result {
            Ok(Event::Open(path, count, img)) => {
                self.src = Some(path);
                self.pages = (1..=count as u32).map(|n| Page { n, turns: 0 }).collect();
                self.position = 0; self.zoom = 1.0; self.edit = false;
                self.set_texture(ctx, img);
                self.notice = "Tệp gốc được giữ nguyên.".into();
            }
            Ok(Event::Preview(img)) => { self.set_texture(ctx, img); self.notice.clear(); }
            Ok(Event::Saved(out)) => self.notice = format!("Đã lưu: {}", out.display()),
            Err(err) => { self.notice = format!("{err:#}"); self.error = true; }
        }
    }
    fn set_texture(&mut self, ctx: &egui::Context, img: egui::ColorImage) {
        self.texture = Some(ctx.load_texture("page", img, egui::TextureOptions::LINEAR));
    }
}
impl eframe::App for Viewer {
    fn update(&mut self, ctx: &egui::Context, _: &mut eframe::Frame) {
        self.receive(ctx);
        let ready = self.pending.is_none();
        let dropped = ctx.input(|i| i.raw.dropped_files.first().and_then(|d| d.path.clone()));
        if ready { if let Some(p) = dropped { self.load(ctx, p); } }
        egui::TopBottomPanel::top("masthead").show(ctx, |ui| {
            ui.add_space(8.0);
            ui.horizontal(|ui| {
                ui.heading(RichText::new("Gọn PDF").strong().color(Color32::from_rgb(38,62,125)));
                ui.separator();
                ui.label(RichText::new("Công cụ PDF trên máy").weak());
                ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| { ui.label("Ngoại tuyến"); });
            });
            ui.add_space(7.0);
        });
        egui::TopBottomPanel::bottom("status").show(ctx, |ui| {
            ui.add_space(5.0);
            if self.pending.is_some() { ui.horizontal(|ui| { ui.spinner(); ui.label(&self.notice); }); }
            else if self.error { ui.colored_label(Color32::from_rgb(166,37,49), &self.notice); }
            else if !self.notice.is_empty() { ui.label(&self.notice); }
            else { ui.label("Không tải tài liệu lên mạng."); }
            ui.add_space(5.0);
        });
        egui::SidePanel::left("tools").default_width(230.0).resizable(true).show(ctx, |ui| {
            ui.add_space(12.0);
            ui.heading("Tệp và công cụ");
            ui.add_space(9.0);
            ui.add_enabled_ui(ready, |ui| {
                if ui.button("Mở PDF…").clicked() || ui.input(|i| i.modifiers.command && i.key_pressed(egui::Key::O)) {
                    if let Some(p)=FileDialog::new().add_filter("PDF",&["pdf"]).pick_file() { self.load(ctx,p); }
                }
                if ui.button("Ảnh → PDF…").clicked() { self.photos(ctx); }
                if ui.button("Gộp nhiều PDF…").on_hover_text("Các tệp được ghép theo thứ tự hộp chọn trả về. Có thể sắp lại trang sau khi mở bản đã ghép.").clicked() { self.confirm_merge=true; }
                if self.src.is_some() {
                    ui.add_space(5.0);
                    ui.separator();
                    ui.label("PDF → ảnh (trang đang xem)");
                    ui.horizontal(|ui| {
                        if ui.button("PNG…").clicked() { self.export_image(ctx,false); }
                        if ui.button("JPG…").clicked() { self.export_image(ctx,true); }
                    });
                    ui.checkbox(&mut self.edit,"Chỉnh thứ tự / xoay trang");
                    if self.edit {
                        if ui.button("Lưu PDF mới…").clicked() { self.confirm_edit = true; }
                        ui.label(RichText::new("Giữ nguyên nội dung in; chú thích/liên kết, biểu mẫu và dấu trang có thể mất. Xóa trang không phải che dữ liệu.").small());
                    }
                }
            });
            if self.src.is_some() {
                ui.separator();
                ui.strong("Các trang");
                egui::ScrollArea::vertical().show(ui, |ui| {
                    let mut selected = None;
                    for (i,p) in self.pages.iter().enumerate() {
                        let txt=if p.turns==0 { format!("Trang {}  •  gốc {}", i+1,p.n) } else { format!("Trang {}  •  gốc {}  •  {}°",i+1,p.n,p.turns as u16*90) };
                        if ui.add_enabled(ready,egui::Button::selectable(i==self.position,txt)).clicked() { selected=Some(i); }
                    }
                    if let Some(i)=selected { self.select(ctx,i); }
                });
            }
        });
        egui::CentralPanel::default().show(ctx, |ui| {
            if let Some(src)=&self.src {
                ui.heading(src.file_name().unwrap_or_default().to_string_lossy());
                ui.add_space(4.);
                ui.add_enabled_ui(ready, |ui| {
                    ui.horizontal_wrapped(|ui| {
                        if ui.add_enabled(self.position>0,egui::Button::new("← Trang trước")).clicked() { self.select(ctx,self.position-1); }
                        ui.strong(format!("{} / {}",self.position+1,self.pages.len()));
                        if ui.add_enabled(self.position+1<self.pages.len(),egui::Button::new("Trang sau →")).clicked() { self.select(ctx,self.position+1); }
                        ui.separator();
                        ui.add(egui::Slider::new(&mut self.zoom,0.6..=2.4).text("Thu phóng").max_decimals(1));
                    });
                    if self.edit {
                        ui.horizontal_wrapped(|ui| {
                            if ui.button("Xoay trái").clicked() { self.pages[self.position].turns=(self.pages[self.position].turns+3)%4; }
                            if ui.button("Xoay phải").clicked() { self.pages[self.position].turns=(self.pages[self.position].turns+1)%4; }
                            if ui.add_enabled(self.position>0,egui::Button::new("Đưa lên")).clicked() { self.pages.swap(self.position,self.position-1);self.position-=1; }
                            if ui.add_enabled(self.position+1<self.pages.len(),egui::Button::new("Đưa xuống")).clicked() { self.pages.swap(self.position,self.position+1);self.position+=1; }
                            if ui.add_enabled(self.pages.len()>1,egui::Button::new("Bỏ trang")).clicked() {
                                self.pages.remove(self.position);
                                self.position=self.position.min(self.pages.len()-1);
                                self.refresh(ctx);
                            }
                        });
                    }
                });
                ui.separator();
                if let Some(tex)=&self.texture {
                    let turns=self.pages[self.position].turns;
                    let size=tex.size_vec2();
                    let swapped=turns%2==1;
                    let bounds=if swapped {egui::vec2(size.y,size.x)}else{size};
                    let scale=(ui.available_width()/bounds.x).min(ui.available_height()/bounds.y).min(1.0).max(0.08)*self.zoom;
                    egui::ScrollArea::both().auto_shrink([false,false]).show(ui,|ui|{
                        let (space,_)=ui.allocate_exact_size(bounds*scale,egui::Sense::hover());
                        let r=egui::Rect::from_center_size(space.center(),size*scale);
                        let angle=f32::from(turns)*std::f32::consts::FRAC_PI_2;
                        let center=r.center();
                        let mut mesh=egui::Mesh::with_texture(tex.id());
                        mesh.add_rect_with_uv(r,egui::Rect::from_min_max(egui::pos2(0.,0.),egui::pos2(1.,1.)),Color32::WHITE);
                        let (si,co)=angle.sin_cos();
                        for v in &mut mesh.vertices { let p=v.pos-center; v.pos=center+egui::vec2(p.x*co-p.y*si,p.x*si+p.y*co); }
                        ui.painter().add(egui::Shape::mesh(mesh));
                    });
                }
            } else {
                ui.add_space(68.0);
                ui.vertical_centered(|ui| {
                    ui.heading(RichText::new("Đọc và sửa trang PDF").size(29.0));
                    ui.add_space(9.0);
                    ui.label("Kéo một PDF vào đây hoặc chọn Mở PDF bên trái.");
                    ui.label("Ảnh JPG/PNG có thể ghép thành PDF A4.");
                });
            }
        });
        if self.confirm_merge {
            egui::Window::new("Gộp nhiều PDF").collapsible(false).resizable(false).show(ctx, |ui| {
                ui.label("Bản gộp có thể mất chú thích, liên kết, biểu mẫu và dấu trang.");
                ui.horizontal(|ui| {
                    if ui.button("Quay lại").clicked() { self.confirm_merge=false; }
                    if ui.button("Chọn PDF để gộp…").clicked() { self.confirm_merge=false; self.merge(ctx); }
                });
            });
        }
        if self.confirm_edit {
            egui::Window::new("Lưu bản PDF đã chỉnh").collapsible(false).resizable(false).show(ctx, |ui| {
                ui.label("Tệp gốc không thay đổi. Bản mới có thể mất chú thích, liên kết, biểu mẫu và dấu trang.");
                ui.horizontal(|ui| {
                    if ui.button("Quay lại").clicked() { self.confirm_edit=false; }
                    if ui.button("Chọn chỗ lưu bản mới…").clicked() { self.confirm_edit=false; self.save_pdf(ctx); }
                });
            });
        }
    }
}
fn main() -> eframe::Result {
    let first=std::env::args_os().nth(1);
    eframe::run_native("Gọn PDF", eframe::NativeOptions {
        viewport: egui::ViewportBuilder::default().with_inner_size([1120.,740.]).with_min_inner_size([740.,520.]),
        renderer: eframe::Renderer::Glow,
        ..Default::default()
    }, Box::new(move |cc| {
        cc.egui_ctx.set_visuals(egui::Visuals::light());
        if let Some(windir)=std::env::var_os("WINDIR") {
            let fonts=PathBuf::from(windir).join("Fonts");
            if let Ok(data)=fs::read(fonts.join("segoeui.ttf")).or_else(|_|fs::read(fonts.join("arial.ttf"))) {
                let mut registry=egui::FontDefinitions::default();
                registry.font_data.insert("system-ui".into(), std::sync::Arc::new(egui::FontData::from_owned(data)));
                registry.families.entry(egui::FontFamily::Proportional).or_default().insert(0,"system-ui".into());
                cc.egui_ctx.set_fonts(registry);
            }
        }
        let mut v=Viewer { zoom:1., ..Default::default() };
        if let Some(first)=first {v.load(&cc.egui_ctx,PathBuf::from(first));}
        Ok(Box::new(v))
    }))
}
