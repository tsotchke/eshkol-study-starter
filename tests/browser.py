"""Exercise the actual classroom handout and public answer-file path in Chrome."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
from pathlib import Path
from threading import Thread
from urllib.parse import urljoin, urlparse

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def exercise(browser, base, out, width):
    context = browser.new_context(viewport={"width": width, "height": 960}, service_workers="block")
    page = context.new_page()
    page.set_default_timeout(70000)
    loads, errors = [], []
    page.on("pageerror", lambda error: errors.append(str(error)[:180]))
    page.on("request", lambda req: loads.append(req.url))

    def el(k):
        return page.locator("#" + k)

    def download(k, name):
        with page.expect_download(timeout=180000) as pending:
            el(k).click()
        path = out / f"{width}-{name}"
        pending.value.save_as(path)
        return path

    def open_page(url):
        page.goto(url, timeout=160000)
        expect(el("engine")).to_contain_text("offline", timeout=80000)
        expect(el("title")).to_contain_text("water")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")

    open_page(base)
    expect(el("reveal")).to_be_hidden()
    el("pickC").click()
    el("equation").fill("(define y 1)")
    el("previewRule").click()
    expect(el("error")).to_be_visible()
    el("equation").fill("(+ 800 (* 30 x))")
    el("previewRule").click()
    expect(el("predicted")).to_contain_text("1220")
    el("lock").click()
    expect(el("error")).to_contain_text("reason")
    el("reason").fill("Try a smaller slope. </script> & $1")
    el("lock").click()
    expect(el("reveal")).to_be_visible()
    expect(el("equation")).to_have_attribute("readonly", "")
    before = download("save", "prediction.json")
    data = json.loads(before.read_bytes())
    assert len(data["rows"]) == 12 and data["editions"][-1]["start"] == 12
    assert not [u for u in loads if urlparse(u).path.endswith("readings.csv")]
    el("reveal").click()
    expect(el("results")).to_be_visible()
    expect(el("finding")).to_contain_text("123 mm")
    assert [u for u in loads if urlparse(u).path.endswith("readings.csv")] == [urljoin(base, "readings.csv")]
    assert len(loads) == 2, loads
    scores = json.loads(download("resultFile", "scores.json").read_bytes())
    assert scores["misses"] == {"a": 0, "b": 0, "submitted": 2}
    assert math.isclose(scores["mae"]["a"], 6.202214452214361, abs_tol=1e-9)
    assert math.isclose(scores["mae"]["b"], 8.609140859140774, abs_tol=1e-9)
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    print("PASS", width, "equation, baseline, answer isolation, held-out scores", flush=True)

    el("studio").locator("summary").click()
    blank = download("handout", "handout.html")
    assert "Try a smaller slope" not in blank.read_text(encoding="utf-8")
    context.set_offline(True)
    open_page(blank.as_uri())
    tampered = json.loads(before.read_bytes())
    tampered["editions"][-1]["limit"] = 50
    bad = out / f"{width}-changed.json"
    bad.write_text(json.dumps(tampered), encoding="utf-8")
    el("saved").set_input_files(bad)
    expect(el("error")).to_contain_text("limits")
    el("saved").set_input_files(before)
    expect(el("receipt")).to_contain_text("</script> & $1")
    expect(el("reveal")).to_be_hidden()
    incorrect = out / f"{width}-bad.csv"
    incorrect.write_bytes(b"x,y\n15,1\n14,2\n")
    el("csv").set_input_files(incorrect)
    expect(el("error")).to_contain_text("order")
    expect(el("results")).to_be_hidden()
    el("csv").set_input_files(ROOT / "examples/harbor-readings.csv")
    expect(el("results")).to_be_visible()
    assert page.evaluate("grade") == scores
    el("again").click()
    expect(el("stage")).to_contain_text("Practice")
    el("studio").locator("summary").click()
    el("newBase").set_input_files(ROOT / "studies/spring.json")
    expect(el("title")).to_contain_text("stretch")
    el("pickB").click()
    el("reason").fill("Curvature is visible.")
    el("lock").click()
    el("csv").set_input_files(ROOT / "examples/spring-readings.csv")
    expect(el("results")).to_be_visible()
    assert page.evaluate("grade.misses.submitted") == 0
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors, errors
    print("PASS", width, "offline copy, reopened prediction, invalid files, second exercise", flush=True)
    context.close()


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--out", type=Path, required=True)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--url")
    mode.add_argument("--site", type=Path)
    args = cli.parse_args()
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=False)
    server = None
    if args.site:
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(args.site)))
        Thread(target=server.serve_forever, daemon=True).start()
    try:
        base = args.url or f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel=None if os.getenv("STUDY_CHROMIUM") else "chrome",
                                         headless=True, timeout=160000)
            for size in (1280, 390):
                exercise(browser, base, args.out, size)
            browser.close()
    finally:
        if server:
            server.shutdown()
            server.server_close()
