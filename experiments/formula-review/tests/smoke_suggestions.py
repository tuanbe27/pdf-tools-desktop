"""Kiểm tra DOM offline từ review.html do EXE --suggestions sinh trên dev."""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

NAME = "H11-text-scan"


def run(directory):
    source = directory / "predictions.json"
    raw_bytes = source.read_bytes()
    raw = json.loads(raw_bytes)
    meta = json.loads((directory / "review-meta.json").read_bytes())
    proposal = meta[NAME]["suggestions"][0]
    corrected = raw[NAME][:proposal["start"]] + proposal["to"] + raw[NAME][proposal["end"]:]
    assert len(meta[NAME]["suggestions"]) == 1
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_context(offline=True).new_page()
        page.set_default_timeout(3500)
        errors, remote = [], []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("request", lambda req: remote.append(req.url) if req.url.startswith("http") else None)
        page.goto((directory / "review.html").as_uri())

        def select(id_):
            index = sorted(raw).index(id_)
            page.select_option("#choice", index=index)
            page.wait_for_selector("#accept:enabled")

        def download(button):
            with page.expect_download() as event:
                page.click(button)
            return event.value.path()

        if "--manual-hint" in sys.argv:
            select("H10-text-clear")
            assert meta["H10-text-clear"]["manualReviewHint"] in {"mixed-symbols","mixed-and-low-confidence"}
            assert page.locator("#mixed-hint").is_visible()
            assert "không tự tách" in page.locator("#mixed-hint").inner_text()
            assert page.input_value("#edited") == raw["H10-text-clear"]
            select("H01-text-clear")
            assert not meta["H01-text-clear"]["manualReviewHint"]
            assert page.locator("#mixed-hint").is_hidden()
        select(NAME)
        assert page.locator("#advice").is_visible()
        assert page.locator("#raw").text_content() == raw[NAME]
        assert page.locator("#raw mark").count() and page.input_value("#edited") == raw[NAME]
        assert any(m["weak"] for m in meta.values()), "Real Tesseract low confidence spans missing"
        confidence_id = next(id_ for id_, m in meta.items() if m["weak"])
        select(confidence_id)
        assert page.locator('#raw mark[title*="confidence"]').count()
        select(NAME)
        page.locator("#suggestions button").first.click()
        assert page.input_value("#edited") == corrected
        assert page.locator("#raw").text_content() == raw[NAME]
        page.locator("#suggestions button").last.click()
        assert page.input_value("#edited") == raw[NAME]
        draft_path = download("#save")
        data = json.loads(draft_path.read_bytes())
        record = next(x for x in data["records"] if x["id"]==NAME)
        assert data["version"]==2 and record["raw"]==record["edited"]==raw[NAME]
        assert record["suggested"]==corrected and record["suggestions"][0]["decision"]=="rejected"
        assert not record["checked"]

        page.reload()
        page.set_input_files("#file", draft_path)
        page.wait_for_selector("#note:text('Đã mở bản nháp.')")
        select(NAME)
        assert "Đã bỏ qua" in page.locator("#suggestions").inner_text()
        page.locator("#suggestions button").first.click()
        assert page.input_value("#edited") == corrected
        page.click("#accept")
        for id_ in sorted(raw):
            if id_ != NAME:
                select(id_)
                page.click("#accept")
        page.select_option("#format", "review-json")
        final = json.loads(download("#export").read_bytes())
        record = next(x for x in final["records"] if x["id"]==NAME)
        assert record["checked"] and record["edited"]==record["suggested"]==corrected
        assert record["raw"]==raw[NAME] and record["suggestions"][0]["decision"]=="accepted"
        page.select_option("#format", "json")
        legacy = json.loads(download("#export").read_bytes())
        assert legacy==dict(raw, **{NAME:corrected}), "classic export changed shape"
        assert not errors and not remote, (errors,remote)
        assert source.read_bytes() == raw_bytes
        print(f"PASS gợi ý, confidence thật, áp dụng/bỏ qua, nháp, hai xuất JSON. Chrome {browser.version}; HTTP(S)=0; page errors=0.")
        browser.close()


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    run(Path(sys.argv[1]).resolve(strict=True))
