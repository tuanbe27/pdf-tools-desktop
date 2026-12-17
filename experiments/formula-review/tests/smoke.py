"""Offline black-box smoke. Synthetic predictions only, not model or OCR metrics."""
from pathlib import Path
import json
import shutil
import subprocess
import tempfile
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / "target" / "release" / "formula-review.exe"
CROPS = ROOT.parents[1] / "benchmarks" / "ocr" / "crops"
A, B, C = "A01-formula-clear", "A01-formula-scan", "A02-formula-clear"
RAW = r'\frac{1}{?} </script><script>document.title="injected"</script> & gốc'


def run(folder):
    crops = folder / "crops"
    crops.mkdir()
    for key in (A, B, C):
        shutil.copyfile(CROPS / (key + ".png"), crops / (key + ".png"))
    source = folder / "predictions.json"
    output = folder / "review.html"
    args = [EXE, source, crops, output, "--demo"]
    source.write_text('{"../oops":"bad"}', encoding="utf-8")
    assert subprocess.run(args, capture_output=True).returncode and not output.exists()
    original = json.dumps({A: RAW, B: "", "M01-text-clear": "ignored"}, ensure_ascii=False)
    source.write_text(original, encoding="utf-8")
    subprocess.run(args, check=True)
    snapshot = output.read_bytes()
    assert subprocess.run(args, capture_output=True).returncode and output.read_bytes() == snapshot
    assert source.read_text(encoding="utf-8") == original
    print("PASS CLI: orphan ID rejected; input preserved; existing output protected")

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        context = browser.new_context(offline=True)
        page = context.new_page()
        page.set_default_timeout(3500)
        errors, remote = [], []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("request", lambda req: remote.append(req.url) if req.url.startswith("http") else None)

        def download(selector):
            with page.expect_download() as result:
                page.locator(selector).click()
            return result.value.path()

        page.goto(output.as_uri())
        page.wait_for_selector("#accept:enabled")
        assert page.locator("#raw").inner_text() == RAW and page.title().startswith("Soát")
        assert page.locator("#demo").is_visible()
        assert page.locator("#mixed-hint").is_hidden()
        for width, height in [(1366, 768), (768, 1024), (375, 812)]:
            page.set_viewport_size({"width": width, "height": height})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.locator("#crop").click()
            assert page.locator("#crop").get_attribute("aria-pressed") == "true"
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.locator("#crop").click()
        print("PASS desktop / tablet / phone widths, zoom and inert HTML injection")
        first = r"\frac{1}{2}"
        page.fill("#edited", first)
        page.click("#accept")
        assert page.locator("#accept").is_disabled() and page.locator("#export").is_disabled()
        draft = download("#save")
        data = json.loads(draft.read_bytes())
        assert data["records"][0]["raw"] == RAW and data["records"][0]["edited"] == first
        assert data["records"][1]["raw"] == "" and data["records"][2]["raw"] is None
        page.reload()
        bad = folder / "wrong.json"
        data["records"][0]["hash"] = "other-crop"
        bad.write_text(json.dumps(data), encoding="utf-8")
        page.set_input_files("#file", bad)
        page.wait_for_selector("#note:text('không hợp lệ')")
        assert page.input_value("#edited") == RAW
        page.set_input_files("#file", draft)
        page.wait_for_selector("#note:text('Đã mở')")
        assert page.input_value("#choice").endswith(B)
        page.fill("#edited", "x²")
        page.click("#accept")
        page.fill("#edited", "căn")
        page.click("#accept")
        assert page.is_enabled("#export")
        page.fill("#edited", "đổi")
        assert page.is_disabled("#export")
        page.click("#accept")
        exported = json.loads(download("#export").read_bytes())
        assert exported == {A: first, B: "x²", C: "đổi"}
        assert not errors and not remote, (errors, remote)
        print("PASS draft roundtrip, wrong-hash rejection, raw retained, missing/blank, approval reset, corrected export")
        print(f"Chrome {browser.version}: HTTP(S) requests={len(remote)}, page errors={len(errors)}")
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=ROOT / "target") as path:
        run(Path(path))