from pathlib import Path
import json, subprocess, tempfile, hashlib, runpy
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[3]
lab=root/"experiments/formula-review"
exe=lab/"target/release/formula-review.exe"
with tempfile.TemporaryDirectory(prefix="r4-step2-smoke-",dir=lab/"target") as d:
    d=Path(d)
    sample=d/"two-columns.pdf"
    fixture=runpy.run_path(str(root/"benchmarks/ocr/r4-text-dev/compare.py"))["fixture"]()
    sample.write_bytes(fixture)
    second=d/"changed.pdf"
    second.write_bytes(fixture.replace(b"Worksheet heading",b"Worksheet Heading"))
    scan=root/"benchmarks/ocr/02-phieu-scan.pdf"
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    before=(sha(sample),sha(scan),sha(second))
    out, blank=d/"with-text",d/"scan"
    subprocess.run([exe,"extract",sample,out],check=True)
    old=sha(out/"layout.json")
    failure=subprocess.run([exe,"extract",sample,out],capture_output=True)
    assert failure.returncode and sha(out/"layout.json")==old
    subprocess.run([exe,"extract",scan,blank],check=True)
    changed=d/"changed"
    subprocess.run([exe,"extract",second,changed],check=True)
    assert before==(sha(sample),sha(scan),sha(second))
    data=json.loads((out/"layout.json").read_bytes())
    assert data["units"]=="pt-top-left"
    p=data["pages"][0]
    assert len(p["lines"])==7 and p["lines"][1]["text"].startswith("Left column")
    assert all(l["words"] and l["words"][0]["glyphs"] and len(l["bbox_pt"])==4 for l in p["lines"])
    with sync_playwright() as playwright:
        browser=playwright.chromium.launch(channel="chrome",headless=True)
        ctx=browser.new_context(offline=True)
        page=ctx.new_page()
        events=[]; errors=[]
        page.on("request", lambda req: events.append(req.url) if req.url.startswith("http") else None)
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto((out/"review.html").as_uri())
        page.wait_for_selector("#accept:enabled",timeout=4000)
        assert "Worksheet heading" in page.locator("#raw").inner_text()
        assert "lớp chữ PDF" in page.locator("body").inner_text()
        for width in (375,768,1366):
            page.set_viewport_size({"width":width,"height":812})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        with page.expect_download() as download:
            page.click("#save")
        draft=download.value.path()
        page.goto((changed/"review.html").as_uri())
        page.set_input_files("#file",draft)
        page.wait_for_selector("#note:text('không hợp lệ')")
        assert "Worksheet Heading" in page.locator("#raw").inner_text()
        page.goto((blank/"review.html").as_uri())
        page.wait_for_selector("#raw")
        assert "không tìm thấy lớp chữ" in page.locator("body").inner_text()
        assert page.locator("#accept").is_disabled()
        assert not events and not errors,(events,errors)
        print(f"PASS independent extract smoke: 7/7 dev lines, glyph geometry, no overwrite, scan informational, responsive. Chrome {browser.version}: 0 HTTP, 0 JS errors.")
        browser.close()
