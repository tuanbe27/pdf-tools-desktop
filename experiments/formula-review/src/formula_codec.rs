//! Native PNG / ByteLevel codec for PP-FormulaNet +M only.
use crate::Result;
use image::{ImageFormat, ImageReader, Limits};
use serde_json::Value;
use std::io::Cursor;

const EDGE: usize = 384;
const AREA_LIMIT: usize = 8_000_000;
const VOCAB_LEN: usize = 50_000;
const SPECIAL: usize = 23;
const PRECISION: i64 = 1 << 22;

fn area(w: usize, h: usize) -> Result<()> {
    match w.checked_mul(h) {
        Some(n) if n > 0 && n <= AREA_LIMIT => Ok(()),
        _ => Err("Kích thước ảnh công thức vượt giới hạn.".into()),
    }
}
fn grayscale(p: &[u8]) -> u8 {
    ((19_595 * u32::from(p[0]) + 38_470 * u32::from(p[1]) + 7_471 * u32::from(p[2]) + 32768)
        >> 16) as u8
}
#[derive(Clone, Copy)]
enum Filter {
    Linear,
    Cubic,
}
impl Filter {
    fn eval(self, x: f64) -> f64 {
        let x = x.abs();
        match self {
            Self::Linear => (1.0 - x).max(0.0),
            Self::Cubic if x < 1.0 => ((1.5 * x - 2.5) * x) * x + 1.0,
            Self::Cubic if x < 2.0 => (((-0.5 * x + 2.5) * x - 4.0) * x) + 2.0,
            Self::Cubic => 0.0,
        }
    }
    fn support(self) -> f64 {
        match self {
            Self::Linear => 1.0,
            Self::Cubic => 2.0,
        }
    }
}

fn kernels(src: usize, end: f64, dst: usize, filter: Filter) -> Vec<(usize, Vec<i64>)> {
    let scale = end / dst as f64;
    let kernel_scale = scale.max(1.0);
    let support = filter.support() * kernel_scale;
    (0..dst)
        .map(|out| {
            let center = (out as f64 + 0.5) * scale;
            let lo = ((center - support + 0.5) as usize).min(src);
            let hi = ((center + support + 0.5) as usize).min(src);
            let weights: Vec<_> = (lo..hi)
                .map(|i| filter.eval((i as f64 - center + 0.5) * (1.0 / kernel_scale)))
                .collect();
            let sum: f64 = weights.iter().sum();
            let coeffs = weights
                .into_iter()
                .map(|x| {
                    if sum == 0.0 { 0 } else { (x / sum * PRECISION as f64).round() as i64 }
                })
                .collect();
            (lo, coeffs)
        })
        .collect()
}

fn resize(
    mut pixels: Vec<u8>,
    size: (usize, usize),
    out: (usize, usize),
    extent: (f64, f64),
    filter: Filter,
) -> Result<Vec<u8>> {
    let (w, h) = size;
    let (tw, th) = out;
    area(tw, th)?;
    area(tw, h)?;
    if w != tw || extent.0 != w as f64 {
        let taps = kernels(w, extent.0, tw, filter);
        let mut dest = vec![0; tw * h * 3];
        for y in 0..h {
            for (x, (lo, coeffs)) in taps.iter().enumerate() {
                let mut acc = [PRECISION / 2; 3];
                for (i, &weight) in coeffs.iter().enumerate() {
                    let at = (y * w + lo + i) * 3;
                    for c in 0..3 {
                        acc[c] += i64::from(pixels[at + c]) * weight;
                    }
                }
                for c in 0..3 {
                    dest[(y * tw + x) * 3 + c] = (acc[c] >> 22).clamp(0, 255) as u8;
                }
            }
        }
        pixels = dest;
    }
    if h != th || extent.1 != h as f64 {
        let taps = kernels(h, extent.1, th, filter);
        let mut dest = vec![0; tw * th * 3];
        for (y, (lo, coeffs)) in taps.iter().enumerate() {
            for x in 0..tw {
                let mut acc = [PRECISION / 2; 3];
                for (i, &weight) in coeffs.iter().enumerate() {
                    let at = ((lo + i) * tw + x) * 3;
                    for c in 0..3 {
                        acc[c] += i64::from(pixels[at + c]) * weight;
                    }
                }
                for c in 0..3 {
                    dest[(y * tw + x) * 3 + c] = (acc[c] >> 22).clamp(0, 255) as u8;
                }
            }
        }
        pixels = dest;
    }
    Ok(pixels)
}

fn reduce(src: &[u8], w: usize, h: usize, fx: usize, fy: usize) -> (Vec<u8>, (usize, usize)) {
    let (out_w, out_h) = (w.div_ceil(fx), h.div_ceil(fy));
    let mut dest = vec![0; out_w * out_h * 3];
    for y in 0..out_h {
        for x in 0..out_w {
            let (x0, y0) = (x * fx, y * fy);
            let (x1, y1) = ((x0 + fx).min(w), (y0 + fy).min(h));
            let mut acc = [0u32; 3];
            for j in y0..y1 {
                for i in x0..x1 {
                    let at = (j * w + i) * 3;
                    for c in 0..3 {
                        acc[c] += u32::from(src[at + c]);
                    }
                }
            }
            let n = ((x1 - x0) * (y1 - y0)) as u32;
            for c in 0..3 {
                // The integer area reduction uses a truncated 24-bit reciprocal.
                let inv = (1u64 << 24) / u64::from(n);
                dest[(y * out_w + x) * 3 + c] = ((u64::from(acc[c] + n / 2) * inv) >> 24) as u8;
            }
        }
    }
    (dest, (out_w, out_h))
}

fn thumbnail_short(long: usize) -> usize {
    // Pillow's thumbnail chooses floor on a tie; the minimized error is aspect,
    // with distinct equations when the original width or height is the long side.
    (EDGE * EDGE / long).max(1)
}

pub(crate) fn prepare_png(bytes: &[u8]) -> Result<Vec<f32>> {
    if bytes.len() > 2 << 20 || !bytes.starts_with(b"\x89PNG\r\n\x1a\n") {
        return Err("PNG công thức không hợp lệ hoặc vượt 2 MiB.".into());
    }
    let mut reader = ImageReader::with_format(Cursor::new(bytes), ImageFormat::Png);
    let mut limits = Limits::default();
    limits.max_image_width = Some(AREA_LIMIT as u32);
    limits.max_image_height = Some(AREA_LIMIT as u32);
    limits.max_alloc = Some(AREA_LIMIT as u64 * 12);
    reader.limits(limits);
    let (w, h) = ImageReader::with_format(Cursor::new(bytes), ImageFormat::Png)
        .into_dimensions()?;
    let (w, h) = (w as usize, h as usize);
    area(w, h)?;
    // Vendor's IMREAD_COLOR discards an alpha channel and strips low bits at
    // 16 bits (unlike DynamicImage::to_rgb8's rounded rescale).
    let img = reader.decode()?;
    let pixels = if matches!(img.color(), image::ColorType::L16 | image::ColorType::La16
        | image::ColorType::Rgb16 | image::ColorType::Rgba16)
    {
        img.to_rgb16().into_raw().into_iter().map(|x| (x >> 8) as u8).collect()
    } else {
        img.to_rgb8().into_raw()
    };
    let gray: Vec<_> = pixels.chunks_exact(3).map(grayscale).collect();
    let min = u32::from(*gray.iter().min().ok_or("Ảnh công thức rỗng.")?);
    let max = u32::from(*gray.iter().max().ok_or("Ảnh công thức rỗng.")?);
    let (mut left, mut top, mut right, mut bottom) = (0, 0, w, h);
    if min < max {
        (left, top, right, bottom) = (w, h, 0, 0);
        for (i, &g) in gray.iter().enumerate() {
            if (u32::from(g) - min) * 255 < (max - min) * 200 {
                let (x, y) = (i % w, i / w);
                left = left.min(x);
                top = top.min(y);
                right = right.max(x + 1);
                bottom = bottom.max(y + 1);
            }
        }
    }
    drop(gray);
    let (cw, ch) = (right - left, bottom - top);
    let mut crop = Vec::with_capacity(cw * ch * 3);
    for y in top..bottom {
        crop.extend_from_slice(&pixels[(y * w + left) * 3..(y * w + right) * 3]);
    }
    drop(pixels);
    let resized = if cw >= ch { (cw * EDGE / ch, EDGE) } else { (EDGE, ch * EDGE / cw) };
    area(resized.0, resized.1)?;
    let linear = resize(
        crop, (cw, ch), resized, (cw as f64, ch as f64), Filter::Linear,
    )?;
    let thumb = if resized.0 > EDGE || resized.1 > EDGE {
        let long = resized.0.max(resized.1);
        let ideal = EDGE as f64 * EDGE as f64 / long as f64;
        let floor = thumbnail_short(long);
        let ceil = (ideal.ceil() as usize).max(1);
        let error = |n: usize| {
            if resized.0 > resized.1 {
                (EDGE as f64 / n as f64 - long as f64 / EDGE as f64).abs()
            } else {
                (n as f64 / EDGE as f64 - EDGE as f64 / long as f64).abs()
            }
        };
        let short = if error(ceil) < error(floor) { ceil } else { floor };
        if resized.0 > resized.1 { (EDGE, short) } else { (short, EDGE) }
    } else {
        resized
    };
    let fx = (resized.0 / thumb.0 / 2).max(1);
    let fy = (resized.1 / thumb.1 / 2).max(1);
    let (reduced, reduced_size) = if fx > 1 || fy > 1 {
        reduce(&linear, resized.0, resized.1, fx, fy)
    } else {
        (linear, resized)
    };
    let small = resize(
        reduced, reduced_size, thumb,
        (resized.0 as f64 / fx as f64, resized.1 as f64 / fy as f64), Filter::Cubic,
    )?;
    let normalize = |b: u8| (f32::from(b) * (1.0 / 255.0) - 0.7931) / 0.1738;
    let convert = |p: &[u8]| {
        normalize(p[0]) * 0.114 + normalize(p[1]) * 0.587 + normalize(p[2]) * 0.299
    };
    let mut out = vec![convert(&[0, 0, 0]); EDGE * EDGE];
    let (offset_x, offset_y) = ((EDGE - thumb.0) / 2, (EDGE - thumb.1) / 2);
    for (i, p) in small.chunks_exact(3).enumerate() {
        out[(offset_y + i / thumb.0) * EDGE + offset_x + i % thumb.0] = convert(p);
    }
    Ok(out)
}

pub(crate) struct Vocab {
    pieces: Vec<Option<Vec<u8>>>,
}
fn byte_value(ch: char) -> Option<u8> {
    let direct = |b: u8| matches!(b, 33..=126 | 161..=172 | 174..=255);
    let cp = u32::from(ch);
    if cp < 256 && direct(cp as u8) {
        Some(cp as u8)
    } else {
        let index = cp.checked_sub(256)? as usize;
        (0u8..=255).filter(|&b| !direct(b)).nth(index)
    }
}
impl Vocab {
    pub(crate) fn from_bytes(bytes: &[u8]) -> Result<Self> {
        if bytes.len() > 2 << 20 {
            return Err("Bảng token +M vượt giới hạn.".into());
        }
        let data: Value = serde_json::from_slice(bytes)?;
        let tokens = data.get("tokens").and_then(Value::as_array)
            .filter(|t| t.len() == VOCAB_LEN)
            .ok_or("Số mục bảng token +M không hợp lệ.")?;
        if data.get("schema").and_then(Value::as_u64) != Some(1)
            || data.get("eos_id").and_then(Value::as_u64) != Some(2)
            || data.as_object().map(|o| o.len()) != Some(3)
        {
            return Err("Phiên bản bảng token +M không hợp lệ.".into());
        }
        let mut pieces = Vec::with_capacity(VOCAB_LEN);
        for (id, value) in tokens.iter().enumerate() {
            if id < SPECIAL {
                if !value.is_null() { return Err("Token đặc biệt +M phải là null.".into()); }
                pieces.push(None);
            } else {
                let p = value.as_str().filter(|s| !s.is_empty() && s.len() <= 1024)
                    .ok_or("Mục bảng token +M không hợp lệ.")?;
                let mapped: Option<Vec<_>> = p.chars().map(byte_value).collect();
                pieces.push(Some(mapped.ok_or("Ký tự ngoài bảng ByteLevel +M.")?));
            }
        }
        Ok(Self { pieces })
    }
}

fn ascii_letters(bytes: &[u8], at: usize) -> usize {
    at + bytes[at..].iter().take_while(|b| b.is_ascii_alphabetic()).count()
}

fn space_end(s: &str, at: usize) -> Option<usize> {
    s.get(at..)?.chars().next().filter(|c| c.is_whitespace()).map(|c| at + c.len_utf8())
}

fn text_commands(s: &str) -> Vec<(usize, usize)> {
    let mut result = Vec::new();
    let mut next = 0;
    let b = s.as_bytes();
    while next < b.len() {
        let Some(slash) = b[next..].iter().position(|&c| c == b'\\').map(|i| next + i) else { break; };
        next = slash + 1;
        let end = ascii_letters(b, next);
        if !matches!(&s[next..end], "operatorname" | "mathrm" | "text" | "mathbf") { continue; }
        let Some(start) = [space_end(s, end).unwrap_or(end), end]
            .into_iter()
            .find_map(|p| {
                let p = p + usize::from(b.get(p) == Some(&b'*'));
                (b.get(p..p+2) == Some(b" {")).then_some(p + 2)
            })
        else { continue; };
        let Some(close) = b[start..].iter().position(|&c| c == b'}' || c == b'\n')
            .map(|i| start+i).filter(|&i| b[i] == b'}')
        else { continue; };
        result.push((slash, close+1));
        next = close+1;
    }
    result
}

fn unwrap_cjk(s: &str) -> String {
    let mut out = String::new();
    let mut rest = s;
    while let Some(i) = rest.find("\\text") {
        out.push_str(&rest[..i]);
        let after = &rest[i+5..];
        let found = after.trim_start_matches(char::is_whitespace).strip_prefix('{')
            .and_then(|t| {
                let end = t.find(['{', '}'])?;
                (t.as_bytes()[end] == b'}' && t[..end].chars().any(|x| matches!(x, '\u{4e00}'..='\u{9fff}')))
                    .then_some((&t[..end], &t[end+1..]))
            });
        if let Some((inside, tail)) = found {
            out.push_str(inside);
            rest = tail;
        } else {
            out.push_str("\\text");
            rest = after;
        }
    }
    out.push_str(rest);
    out
}

fn no_letter(c: char) -> bool {
    // The vendor regex's union of non-word, underscore and decimal digits.
    !c.is_alphanumeric() || c.is_numeric()
}

fn remove_spacing(s: &str, left: fn(char)->bool, right: fn(char)->bool, protect: bool) -> String {
    let chars: Vec<_> = s.chars().collect();
    let mut out = String::with_capacity(s.len());
    let mut at = 0;
    while at < chars.len() {
        let current = chars[at];
        if left(current) && !(protect && current == '\\' && chars.get(at+1) == Some(&' ')) {
            let mut end = at + 1;
            while chars.get(end).is_some_and(|c| c.is_whitespace()) {
                end += 1;
                if chars.get(end).copied().is_some_and(right) {
                    break;
                }
            }
            if end > at + 1 && chars.get(end).copied().is_some_and(right) {
                out.push(current);
                out.push(chars[end]);
                at = end + 1;
                continue;
            }
        }
        out.push(current);
        at += 1;
    }
    out
}

fn normalize(text: &str) -> Result<String> {
    // PaddleX strips double quotes, unwraps non-nested CJK text groups,
    // and protects explicit TeX control-word spacing. Unlike ftfy we
    // do not try to guess how damaged Unicode should be reconstructed.
    let mut s = unwrap_cjk(text).replace('"', "");
    let mut protected = Vec::new();
    for (start, end) in text_commands(&s) {
        let body = &s[start..end];
        for (pos, _) in body.match_indices('\\') {
            let stop = ascii_letters(body.as_bytes(), pos+1);
            let token = &body[pos..stop];
            if stop == pos+1 || matches!(token, "\\operatorname" | "\\mathrm" | "\\text" | "\\mathbf") {
                continue;
            }
            if space_end(body, stop)
                .and_then(|e| body[e..].chars().next())
                .is_some_and(|x| x.is_alphanumeric() || x == '_')
            {
                protected.push(token.to_owned());
            }
        }
    }
    if protected.len() > 512 {
        return Err("Quá nhiều nhóm khoảng trắng trong LaTeX công thức.".into());
    }
    for token in protected {
        s = s.replace(&token, &format!("{token}XXXXXXX")).replace(' ', "");
        if s.len() > 64 << 10 {
            return Err("Hậu xử lý LaTeX công thức vượt giới hạn.".into());
        }
    }
    // The vendor then retries its text macro regex; if the marker pass
    // was used, all literal spaces are gone so it has no matches.
    let ascii_letter = |c: char| c.is_ascii_alphabetic();
    loop {
        let next = remove_spacing(&s, no_letter, no_letter, true);
        let next = remove_spacing(&next, no_letter, ascii_letter, true);
        let next = remove_spacing(&next, ascii_letter, no_letter, false);
        if next == s { break; }
        s = next;
    }
    Ok(s.replace("XXXXXXX", " "))
}



pub(crate) fn decode(ids: &[i64], vocab: &Vocab) -> Result<String> {
    if ids.is_empty() || ids.len() > 4096 {
        return Err("Chuỗi token công thức vượt giới hạn.".into());
    }
    let mut bytes = Vec::new();
    for &id in ids {
        let token = usize::try_from(id).ok().and_then(|i| vocab.pieces.get(i))
            .ok_or("Model công thức trả về mã token không hợp lệ.")?;
        if id == 2 { break; }
        if let Some(token) = token {
            if bytes.len() + token.len() > 64 << 10 {
                return Err("Chuỗi LaTeX công thức vượt giới hạn.".into());
            }
            bytes.extend_from_slice(token);
        }
    }
    normalize(&String::from_utf8_lossy(&bytes))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn bytes_then_eos() {
        let mut pieces = vec![None; 25];
        pieces[23] = Some(vec![b'\\', b'p', b'i', b' ', 0xc3]);
        pieces[24] = Some(vec![0xa9]);
        let vocab = Vocab { pieces };
        assert_eq!(decode(&[0, 23, 24, 2, 23], &vocab).unwrap(), "\\pi é");
        assert!(decode(&[27], &vocab).is_err());
        assert_eq!(byte_value('Ġ'), Some(b' '));
        assert_eq!(byte_value('Ċ'), Some(b'\n'));
    }
    #[test]
    fn white_pixel_is_normalized_and_bounded() {
        let p = image::RgbImage::from_pixel(4, 4, image::Rgb([255; 3]));
        let mut output = Cursor::new(Vec::new());
        p.write_to(&mut output, ImageFormat::Png).unwrap();
        let all = prepare_png(&output.into_inner()).unwrap();
        assert_eq!(all.len(), EDGE * EDGE);
        assert!(all.iter().all(|&f| (f - 1.19045).abs() < 0.001));
        assert!(prepare_png(b"not PNG").is_err());
    }

    // DEV only; either both explicit local dirs are set, or this test is skipped.
    #[test]
    fn compare_pinned_dev_tensors_if_present() {
        let Some(crops) = std::env::var_os("GON_CODEC_DEV_PNG") else { return; };
        let Some(tensors) = std::env::var_os("GON_CODEC_DEV_TENSORS") else { return; };
        let crops = std::path::PathBuf::from(crops);
        let tensors = std::path::PathBuf::from(tensors);
        assert!(!crops.to_string_lossy().to_lowercase().contains("holdout"));
        assert!(!tensors.to_string_lossy().to_lowercase().contains("holdout"));
        let mut seen = 0;
        let mut changed = 0usize;
        let mut worst = 0.0f32;
        for row in std::fs::read_dir(tensors).unwrap() {
            let file = row.unwrap().path();
            if file.extension().and_then(|s| s.to_str()) != Some("f32") { continue; }
            let stem = file.file_stem().unwrap().to_string_lossy();
            let truth = std::fs::read(&file).unwrap();
            let png = std::fs::read(crops.join(format!("{stem}.png"))).unwrap();
            let values = prepare_png(&png).unwrap();
            assert_eq!(truth.len(), values.len()*4);
            let mut max = 0.0f32;
            let mut errors = 0usize;
            for (bytes, got) in truth.chunks_exact(4).zip(values) {
                let want = f32::from_le_bytes(bytes.try_into().unwrap());
                let error = (want-got).abs();
                max = max.max(error);
                errors += usize::from(error > 1e-5);
            }
            println!("{stem} max_abs={max:.9} count_gt_1e-5={errors}");
            worst = worst.max(max);
            changed += errors;
            seen += 1;
        }
        println!("DEV crop count={seen} worst={worst:.9} count_gt_1e-5={changed}");
        assert!(seen > 0);
    }

    #[test]
    fn odd_factor_reduction_uses_vendor_fixed_reciprocal() {
        let (pixels, dims) = reduce(&[100,100,100,101,101,101,101,101,101],3,1,3,1);
        assert_eq!(dims, (1,1));
        assert_eq!(pixels, [100;3]);
        let (pixels, _) = reduce(&[100,100,100,101,101,101,101,101,101,101,101,101],4,1,4,1);
        assert_eq!(pixels, [101;3]);
    }

    #[test]
    fn latex_spacing_and_cjk() {
        assert_eq!(normalize(r"f ( x ) = \sin x + 1 ").unwrap(), r"f(x)=\sin x+1 ");
        assert_eq!(normalize(r"\text {中文} + x").unwrap(), r"中文 +x");
        assert_eq!(normalize(r"\beta\ x + y").unwrap(), r"\beta\ x+y");
        assert_eq!(normalize(r"\operatorname { \sin x }").unwrap(), r"\operatorname{\sin x}");
    }

    #[test]
    fn compare_pinned_dev_decode_if_present() {
        let Some(vocab) = std::env::var_os("GON_CODEC_DEV_VOCAB") else { return; };
        let Some(reference) = std::env::var_os("GON_CODEC_DEV_REFERENCE") else { return; };
        let reference = std::path::PathBuf::from(reference);
        assert!(!reference.to_string_lossy().to_lowercase().contains("holdout"));
        let vocab = Vocab::from_bytes(&std::fs::read(vocab).unwrap()).unwrap();
        for variant in ["fp32", "int8-hoist"] {
            let raw: Value = serde_json::from_slice(&std::fs::read(
                reference.join(format!("ort-plusm-{variant}-original36-tokens.json")),
            ).unwrap()).unwrap();
            let expected: Value = serde_json::from_slice(&std::fs::read(
                reference.join(format!("ort-plusm-{variant}-original36-predictions.json")),
            ).unwrap()).unwrap();
            let rows = raw.get("tokens").unwrap_or(&raw).as_object().unwrap();
            let expected = expected.as_object().unwrap();
            assert_eq!(rows.len(), 36);
            assert_eq!(expected.len(), rows.len());
            let mut matched = 0;
            for (id, indices) in rows {
                let tokens: Vec<i64> = indices.as_array().unwrap().iter()
                    .map(|i| i.as_i64().unwrap()).collect();
                let decoded = decode(&tokens,&vocab).unwrap();
                let want = expected[id].as_str().unwrap();
                if decoded==want {
                    matched+=1;
                } else {
                    println!("{variant} {id}: native={decoded:?} vendor={want:?}");
                }
            }
            println!("{variant} native decode exact DEV = {matched}/{}", rows.len());
        }
    }

}
