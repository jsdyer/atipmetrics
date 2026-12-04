"""Exercise published chart behaviour against the local snapshot."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=root)) as server:
    Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROME_BIN"))
        page = browser.new_page(viewport={"width": 390, "height": 844})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        page.click("#backlog-example")
        assert page.input_value("#scope") == "exclude-ircc"
        assert page.input_value("#view") == "backlog"
        assert "Overdue" in page.inner_text("#trend")
        page.locator("#ranking button").nth(1).click()
        selected = page.input_value("#trace")
        page.select_option("#view", "timing")
        assert "%" in page.inner_text("#trend")
        link = page.url
        page.goto("about:blank")
        page.goto(link)
        page.wait_for_selector("#ranking button")
        assert page.input_value("#trace") == selected
        assert page.input_value("#view") == "timing"
        page.select_option("#law", "privacy")
        assert "Privacy Act" in page.inner_text("#reading")
        page.click("#volume-example")
        assert page.input_value("#view") == "flow"
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.fill("#search", "no matching institution xyz")
        assert page.locator("#visuals").is_hidden()
        page.fill("#search", "Canada")
        assert page.locator("#visuals").is_visible()
        page.click("#open-profile")
        assert page.inner_text("#institution") == page.input_value("#trace")
        assert not errors, errors
        browser.close()
    server.shutdown()
