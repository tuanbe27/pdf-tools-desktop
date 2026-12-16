"""End-to-end test on an extracted Windows package using real archived predictions."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT.parents[1] / 'benchmarks' / 'ocr'
CROPS = BENCH / 'crops'
exe = Path(sys.argv[1]).resolve()


def run(tmp):
    probe = tmp / 'ảnh cắt (có dấu).png'
    probe.write_bytes((CROPS / 'M01-text-clear.png').read_bytes())
    out = tmp / 'Kết quả'
    subprocess.run([exe, 'ocr-vie', probe, out], check=True)
    predictions = json.loads((out / 'predictions.json').read_bytes())
    assert sorted(predictions) == ['manual-text-01'] and predictions['manual-text-01'].strip()
    assert not (out / 'inputs.json').exists()
    assert subprocess.run([exe, 'ocr-vie', probe, out], capture_output=True).returncode
    assert json.loads((out / 'predictions.json').read_bytes()) == predictions
    scan = tmp / 'Bản quét'
    subprocess.run([exe, 'ocr-vie', probe, scan, '--scan'], check=True)
    assert json.loads((scan / 'timing.json').read_bytes())['image_scale'] == 1.5
    assert not (scan / 'scan-rasters').exists()
    assert (scan / 'crops' / 'manual-text-01.png').read_bytes() == probe.read_bytes()
    crops = out / 'crops'
    ident = 'A01-formula-clear'
    (crops / (ident+'.png')).write_bytes((CROPS / (ident+'.png')).read_bytes())
    mixed = out / 'mixed.html'
    merge = out / 'mixed.json'
    formula = json.loads((BENCH/'formula'/'predictions.json').read_bytes())[ident]
    assert formula
    predictions[ident] = formula
    merge.write_text(json.dumps(predictions, ensure_ascii=False), encoding='utf-8')
    subprocess.run([exe, 'review', merge, crops, mixed], check=True)
    with sync_playwright() as p:
        b = p.chromium.launch(channel='chrome',headless=True)
        page = b.new_context(offline=True).new_page()
        page.set_viewport_size({'width':375,'height':812})
        network = []
        page.on('request',lambda request:network.append(request.url) if request.url.startswith('http') else None)
        page.goto(mixed.as_uri())
        assert page.locator('#label').inner_text().endswith('LaTeX')
        assert page.locator('#raw').inner_text() == formula
        page.click('#accept',timeout=5000)
        assert page.locator('#label').inner_text().endswith('Tiếng Việt')
        edited = 'Đề kiểm tra Toán: tính diện tích < 5; không làm mất dấu.'
        page.fill('#edited', edited)
        page.click('#accept',timeout=5000)

        def exported(fmt):
            page.select_option('#format',fmt)
            if fmt == 'tex':
                page.once('dialog', lambda dialog: dialog.accept())
            with page.expect_download() as result:
                page.click('#export')
            assert result.value.suggested_filename.endswith(fmt)
            return result.value.path().read_text(encoding='utf-8')
        corrected = json.loads(exported('json'))
        assert corrected == {'manual-text-01':edited,ident:formula}
        assert edited in exported('txt')
        markdown = exported('md')
        assert edited in markdown and chr(96)*3+'latex' in markdown and formula in markdown
        latex = exported('tex')
        assert formula in latex and edited not in latex
        assert not network
        b.close()
    print('PASS: Unicode input path, genuine FormulaNet-S import, JSON/TXT/MD/TEX, no overwrite, 0 HTTP(S) from offline review')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(dir=ROOT / 'target') as name:
        run(Path(name))
