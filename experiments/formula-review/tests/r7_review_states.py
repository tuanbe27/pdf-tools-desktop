"""Offline Windows Chrome review-state regression; requires local Playwright."""
import argparse
import base64
import json
import struct
import tempfile
import zlib
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind+data))

def image():
    png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",10,10,8,0,0,0,0))
    png+=chunk(b"IDAT",zlib.compress((b"\x00"+b"\x7f"*10)*10))+chunk(b"IEND",b"")
    return base64.b64encode(png).decode("ascii")

def run(chrome, template):
    rows=[dict(id=state,kind="formula",hash=state,raw=r"\frac{59^{2}}{67}",png=image(),
               formulaCheck=dict(review_state=state, reason="Synthetic test.", reconstructed=r"(\frac{59}{67})^{2}"))
          for state in ["confirmed","image_required","different"]]
    with tempfile.TemporaryDirectory(prefix="gon-pdf-r7-") as td,sync_playwright() as pw:
        root=Path(td)
        local=root/"review.html"
        html=template.read_text(encoding="utf8")
        assert html.count("<!--DATA-->")==1
        local.write_text(html.replace("<!--DATA-->",json.dumps(dict(demo=False,rows=rows))),encoding="utf8")
        browser=pw.chromium.launch(executable_path=chrome,args=["--disable-background-networking","--disable-component-update"])
        page=browser.new_page(accept_downloads=True,viewport={"width":390,"height":844})
        errors=[]; net=[]
        page.on("pageerror",lambda err: errors.append(str(err)))
        page.on("request",lambda req: net.append(req.url) if req.url.startswith(("http:","https:")) else None)
        page.route("http*://**/*",lambda route: route.abort())
        a=page.locator("#accept"); c=page.locator("#compared"); edit=page.locator("#edited")
        page.goto(local.as_uri()); expect(a).to_be_enabled(); a.click()
        expect(page.locator("#formula-review-state")).to_have_text("Bắt buộc so ảnh")
        expect(a).to_be_disabled(); expect(c).to_be_disabled()
        page.wait_for_function("document.querySelector(\'#crop\').complete && document.querySelector(\'#crop\').naturalWidth>0"); page.locator("#crop").press("Enter"); c.check(); expect(a).to_be_enabled(); a.click()
        expect(page.locator("#formula-review-state")).to_have_text("Lệch")
        expect(a).to_be_disabled(); expect(c).to_be_disabled()
        page.locator("#crop").click(); c.check()
        expect(edit).to_have_value(rows[2]["raw"])
        with page.expect_download() as download:
            page.locator("#save").click()
        saved=Path(download.value.path()).read_bytes()
        payload=json.loads(saved)
        assert payload["version"]==3
        assert payload["records"][1]["checked"] and payload["records"][1]["compared"]
        assert payload["records"][2]["compared"]
        page.reload(); page.locator("#file").set_input_files(dict(name="review.json",mimeType="application/json",buffer=saved))
        expect(page.locator("#note")).to_have_text("Đã mở bản nháp.")
        expect(c).to_be_checked(); expect(a).to_be_enabled(); a.click()
        page.locator("#choice").select_option(index=2)
        edit.fill("56"); expect(a).to_be_disabled(); expect(c).not_to_be_checked(); expect(c).to_be_disabled()
        expect(page.locator("#export")).to_be_disabled()
        page.locator("#choice").select_option(index=0)
        edit.fill("87"); expect(page.locator("#formula-review-state")).to_have_text("Bắt buộc so ảnh (bản đã sửa)")
        expect(a).to_be_disabled()
        assert not errors and not net,(errors,net)
        browser.close()
    print("Chrome offline: confirmed direct; both gates; reload; edit revokes marks; no HTTP or JS errors")

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--chrome",default=r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    cli.add_argument("--template",type=Path,default=Path(__file__).resolve().parents[1]/"src"/"review.html")
    args=cli.parse_args()
    run(args.chrome,args.template)
