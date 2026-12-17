"""Build the authored round-3 reference on a fresh path. Does not invoke OCR."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import unicodedata
import warnings

import matplotlib
from matplotlib import ft2font
from matplotlib.font_manager import FontProperties
from matplotlib.mathtext import MathTextParser
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, __version__ as pillow_version
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
SEED = 87973
VECTOR_PARSER = MathTextParser('path')
NOTO_SHA256 = "4d8e6761424656867019081a1a01336f3cb086982682698714054fc33f782713"
CM_SHA256 = {
    "cmb10.ttf": "074497b50c43ea57597181591f9893d38fc12a87e95104f5657fc2481f61a23a",
    "cmex10.ttf": "af28f0c170723ac776a71bfa595aca09e98d15ae5c3d54ce19afd5619c96a905",
    "cmmi10.ttf": "3092965b8811fd6a6765799664845181fc1dd1330b937f915808c485d316234d",
    "cmr10.ttf": "4dd9761b058c009db9b2145f55ee6617d093c273dd3d6c5b3e43ff6110fa9bf6",
    "cmss10.ttf": "7df91a83d05b2e471ec638cb0b435a360a3c792b09fc42a7da67e91f2e79115a",
    "cmsy10.ttf": "bb226ed932f3f100cd0e52f5e4912ee553b41b69e7bfdb8d3854db0eb6605232",
    "cmtt10.ttf": "6211f09ae93599991afda970c24669dad1a77e253d915624fbf212f702f071d7",
}


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def text_crop(source, font):
    test = Image.new("L", (1, 1), 255)
    left, top, right, bottom = ImageDraw.Draw(test).textbbox((0, 0), source, font=font)
    result = Image.new("L", (right-left+48, bottom-top+40), 255)
    ImageDraw.Draw(result).text((24-left, 20-top), source, font=font, fill=10)
    return result


def math_crop(source, parser, font):
    result = parser.parse("$"+source+"$", dpi=192, prop=font)
    paths = VECTOR_PARSER.parse("$"+source+"$", dpi=192, prop=font)
    for rendered_font, *_ in paths.glyphs:
        if Path(rendered_font.fname).name not in CM_SHA256:
            raise ValueError(f"Unexpected fallback font: {rendered_font.fname}")
    return Image.fromarray(255 - np.asarray(result.image, dtype=np.uint8))


def formula_crop(source, parser, font):
    if source.startswith(r"\begin{cases}"):
        rows = source.removeprefix(r"\begin{cases}").removesuffix(r"\end{cases}").split(r"\\")
        parts = [math_crop(part, parser, font) for part in rows]
        height = sum(part.height for part in parts) + 9
        brace = math_crop(r"\{", parser, font).resize((22, height), Image.Resampling.BICUBIC)
        ink = Image.new("L", (33+max(part.width for part in parts), height), 255)
        ink.paste(brace, (0, 0))
        y = 0
        for part in parts:
            ink.paste(part, (33, y))
            y += part.height + 9
    else:
        ink = math_crop(source, parser, font)
    padded = Image.new("L", (ink.width+48, ink.height+40), 255)
    padded.paste(ink, (24, 20))
    return padded


def simulate_scan(image, index):
    rng = np.random.Generator(np.random.PCG64(SEED+index))
    ratio = (0.53, 0.60, 0.66)[index % 3]
    small = image.resize(tuple(round(x*ratio) for x in image.size), Image.Resampling.LANCZOS)
    small = small.rotate((-0.6, -0.25, 0.3, 0.55)[index % 4], Image.Resampling.BICUBIC, expand=True, fillcolor=251)
    small = small.filter(ImageFilter.GaussianBlur((0.33, 0.50, 0.64)[index % 3]))
    a = np.asarray(small, dtype=np.float64)
    light = np.linspace(-6.0, 2.0, small.width)
    pixels = np.clip(24 + 0.89*a + light + rng.normal(0,2.6,a.shape), 0, 255).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(pixels).save(buf, format="JPEG", quality=(72, 75, 82)[index % 3], optimize=False)
    buf.seek(0)
    with Image.open(buf) as decoded:
        return decoded.copy()


def tags(source, kind):
    predicates = (
        ("greek", bool(re.search(r"[ΩΔλµπρωφβνηγκθ]|\\(?:Omega|Delta|lambda|mu|pi|rho|omega|phi|beta|nu|eta|gamma|kappa|theta)(?![a-zA-Z])", source))),
        ("script", bool(re.search(r"[\^_²³₀₁₂₃]", source))),
        ("units", bool(re.search(r"\\mathrm|°[C]?|\b(?:cm|mm|km|mL|µm|µA|kΩ|kPa|m/s|g/cm|J/|W\b|V\b|N·m|kJ| kg| A\b| Ω)", source))),
        ("decimal", bool(re.search(r"\d(?:\{,\}|,)\d", source))),
        ("fraction", r"\frac" in source),
        ("radical", r"\sqrt" in source),
        ("vector", any(t in source for t in (r"\vec", r"\overrightarrow", r"\hat"))),
        ("limit", r"\lim" in source),
        ("integral", r"\int" in source),
        ("system", r"\begin{cases}" in source),
        ("whitespace", " " in source and kind == "text"),
        ("vietnamese", kind == "text" and any(unicodedata.combining(c) for c in unicodedata.normalize("NFD", source))),
    )
    return [name for name, match in predicates if match] or ["general"]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--font", required=True, type=Path, help="Pinned Noto Serif font; exact SHA required")
    ap.add_argument("--out", required=True, type=Path, help="New output directory; refuses overwrite")
    args = ap.parse_args()
    if digest(args.font) != NOTO_SHA256:
        raise ValueError("Incorrect Noto Serif bytes")
    bundled = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    if any(digest(bundled / name) != value for name, value in CM_SHA256.items()):
        raise ValueError("Incorrect BaKoMa font bytes")
    specimens = json.loads((HERE / "specimens.json").read_text(encoding="utf-8"))
    if set(specimens) != {"text", "formula"} or any(len(v) != 64 or len(set(v)) != 64 for v in specimens.values()):
        raise ValueError("Expected 64 independently authored specimens per kind")
    cmap = TTFont(args.font).getBestCmap()
    if any(ord(c) not in cmap for value in specimens["text"] for c in value):
        raise ValueError("Text source has unmapped glyphs")
    args.out.mkdir()
    (args.out / "crops").mkdir()
    matplotlib.rcParams["mathtext.fontset"] = "cm"
    matplotlib.rcParams["mathtext.fallback"] = None
    font = ImageFont.truetype(args.font, 34, layout_engine=ImageFont.Layout.BASIC)
    prop = FontProperties(size=13, math_fontfamily="cm")
    parser = MathTextParser("agg")
    cases = []
    for kind, prefix in [("text", "R3T"), ("formula", "R3F")]:
        for index, src in enumerate(specimens[kind], 1):
            specimen_id = f"{prefix}{index:02d}"
            with warnings.catch_warnings():
                warnings.simplefilter('error')
                warnings.simplefilter('ignore', DeprecationWarning)
                try:
                    clear = text_crop(src, font) if kind == "text" else formula_crop(src, parser, prop)
                except Exception as exc:
                    raise ValueError(f"Unable to render {specimen_id}: {src}") from exc
            for quality in ("clear", "scan"):
                crop = clear if quality == "clear" else simulate_scan(clear, index + (64 if kind == "formula" else 0))
                case_id = f"{specimen_id}-{kind}-{quality}"
                rel = f"crops/{case_id}.png"
                (args.out / rel).touch(exist_ok=False)
                crop.save(args.out / rel, format="PNG", compress_level=6, dpi=(192,192) if quality == "clear" else None)
                cases.append({
                    "id": case_id, "type": kind, "quality": quality, "expected": src,
                    "image": rel, "sha256": digest(args.out / rel),
                    "specimen": specimen_id, "tags": tags(src, kind),
                })
    spec = {
        "version": "gon-ocr-holdout-r3-1", "seed": SEED,
        "renderer": {"matplotlib": matplotlib.__version__, "matplotlib_freetype": ft2font.__freetype_version__, "pillow": pillow_version, "numpy": np.__version__},
        "fonts": {"noto_serif_sha256": NOTO_SHA256, "bakoma_sha256": CM_SHA256},
        "cases": cases,
    }
    with (args.out / "expected.json").open("x", encoding="utf-8", newline="\n") as fh:
        json.dump(spec, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print(f"Frozen {len(cases)} crops; expected.json SHA-256 {digest(args.out / 'expected.json')}")


if __name__ == "__main__":
    main()
