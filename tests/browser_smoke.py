"""Exercise published chart behaviour against the local snapshot."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import csv
import json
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
        start = f"http://127.0.0.1:{server.server_port}/"
        for width in [1200, 320, 390]:
            page.set_viewport_size({"width":width,"height":844})
            page.goto(start + "#law=ati&year=2024-25")
            page.wait_for_selector("#dl-charts strong")
            assert page.locator("#dl-charts strong").all_text_contents() == ["75.7%","78.0%"]
            page.locator("#dl-modes [data-lens=others]").press("Enter")
            assert page.locator("#dl-charts strong").all_text_contents() == ["69.9%","64.5%"]
            assert page.locator(".dl-files .met").count() == 70 + 65
            assert "fell by 5.4" in page.inner_text("#dl-result")
            assert "rose by 2.3" in page.inner_text("#dl-result")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert page.locator("#dl-volume strong").all_text_contents() == ["81.1%","83.1%"]
            page.click("#dl-share")
            link = page.url
            assert "lens=others&focus=deadlines" in link
            page.goto("about:blank")
            page.goto(link)
            page.wait_for_selector("#dl-charts strong")
            assert "64.5%" in page.inner_text("#dl-charts")
            page.click(".dl-method summary")
            assert page.locator("#dl-sources a[href$='.xlsx']").count() == 2
            page.select_option("#dl-office","Canada Revenue Agency")
            page.click("#dl-modes [data-lens=only]")
            assert "Revenue" in page.inner_text("#dl-label")
            page.click("#dl-trace")
            assert page.input_value("#trace") == "Canada Revenue Agency"
            assert page.input_value("#view") == "timing"
            page.click("#dl-reset")
            page.select_option("#dl-act","privacy")
            assert page.input_value("#law") == "privacy"
            assert "85.1%" in page.inner_text("#dl-charts")
            page.select_option("#dl-period","2021-22")
            assert page.input_value("#year") == "2021-22"
            assert "No workbook" in page.inner_text("#dl-charts")
            assert page.locator("#dl-sources a").count() == 1
            page.goto("about:blank")
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        page.wait_for_selector("#dl-charts strong")
        page.select_option("#dl-period","2025-26")
        assert page.locator("#dl-charts strong").all_text_contents() == ["78.0%","55.6%"]
        page.click("#dl-modes [data-lens=others]")
        assert page.locator("#dl-charts strong").all_text_contents() == ["64.5%","67.9%"]
        assert "rose by 3.4" in page.inner_text("#dl-result")
        assert "fell by 22.4" in page.inner_text("#dl-result")
        page.click(".dl-method summary")
        assert "Immigration, Refugees and Citizenship Canada" in page.inner_text("#dl-coverage")
        page.fill("#search","Department of National Defence")
        with page.expect_download() as export:
            page.click("#export")
        with export.value.path().open() as handle:
            records = {r["Institution"]:r for r in csv.DictReader(handle)}
        assert records["National Defence"]["Institution in workbook"] == "Department of National Defence"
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
        page.goto("about:blank")
        base = f"http://127.0.0.1:{server.server_port}/"
        page.goto(base + "#law=ati&year=2024-25&institution=Canada+Revenue+Agency")
        page.wait_for_selector("#balance")
        assert page.inner_text("#equation") == "1,068 + 2,207 − 2,155 = 1,120"
        assert "1,120" in page.inner_text("#reported") and "matches" in page.inner_text("#reported")
        assert "1,066" in page.inner_text("#prior-close") and "+2" in page.inner_text("#prior-close")
        assert page.locator("#balance-links a[href$='.xlsx']").count() == 2
        page.click("#jump-check")
        assert page.evaluate("document.activeElement.id") == "balance"
        page.click("#review-count")
        page.locator("#review-list button").filter(has_text="Immigration Refugees").click()
        assert "41,510" in page.inner_text("#equation")
        assert "41,521" in page.inner_text("#reported") and "+11" in page.inner_text("#reported")
        assert "41,521" in page.locator("#rows tr").first.inner_text()
        page.click("#balance-links a:last-child")
        share = page.url
        assert "check=1" in share
        page.goto("about:blank")
        page.goto(share)
        page.wait_for_selector("#balance")
        assert "+11" in page.inner_text("#reported")
        with page.expect_download() as export:
            page.click("#export")
        with export.value.path().open() as handle:
            records = {r["Institution"]:r for r in csv.DictReader(handle)}
        ircc = records["Immigration Refugees and Citizenship Canada"]
        assert [ircc[k] for k in ["Carried over","Calculated carryover","Reported minus calculated"]] == ["41521","41510","11"]
        assert records["Canada Revenue Agency"]["Opening minus previous carryover"] == "2"
        page.select_option("#scope","exclude-ircc")
        assert "Immigration Refugees" not in page.locator("#review-list").text_content()
        page.select_option("#trace","Canada Revenue Agency")
        page.select_option("#law","privacy")
        assert "2,086 + 10,027 − 10,728 = 1,385" in page.inner_text("#equation")
        assert "(-2)" in page.inner_text("#prior-close")
        page.click("#open-profile")
        page.get_by_role("button",name="Check 2021-22 Access to Information totals").click()
        assert page.input_value("#law") == "ati"
        assert "No closing count" in page.inner_text("#prior-close")
        assert page.locator("#balance-links a[href$='.xlsx']").count() == 1
        assert page.locator("#review").is_hidden()
        for width in (320, 1280):
            page.set_viewport_size({"width": width, "height": 880})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        # An omitted opening figure cannot silently become a zero or last year's close.
        data = json.loads((root / "data.json").read_text())
        cra = next(r for r in data["years"]["2024-25"]["ati"]["rows"] if r[0]=="Canada Revenue Agency")
        cra[2] = None
        page.route("**/data.json",lambda route: route.fulfill(json=data))
        page.goto("about:blank")
        page.goto(base + "#law=ati&year=2024-25&trace=Canada+Revenue+Agency")
        page.wait_for_selector("#balance")
        assert "missing" in page.inner_text("#equation")
        assert "1,120" in page.inner_text("#reported") and "unavailable" in page.inner_text("#prior-close")
        # Clearing a search keeps the law and fiscal year. They should survive
        # a trip to the other tab alongside the linked international comparison.
        page.select_option("#law", "privacy")
        page.fill("#search", "Canada Revenue")
        page.click("#clear")
        assert page.input_value("#search") == ""
        assert page.input_value("#law") == "privacy"
        assert page.input_value("#year") == "2024-25"
        page.click("#study-link")
        page.wait_for_selector("#annual-ca button")
        assert page.inner_text("#share-ca") == "83.3%"
        assert page.inner_text("#share-uk") == "39.2%"
        assert page.get_attribute("#leaders", "aria-pressed") == "true"
        page.click("#justice")
        assert page.get_attribute("#justice", "aria-pressed") == "true"
        page.locator("#annual-uk button").first.press("Enter")
        assert page.locator("#annual-uk button").first.evaluate("el=>el===document.activeElement")
        assert "period=2021" in page.url
        linked = page.url
        page.click("#local-link")
        assert page.input_value("#law") == "privacy"
        page.goto("about:blank")
        page.goto(linked)
        page.wait_for_selector("#annual-uk button")
        assert page.get_attribute("#justice", "aria-pressed") == "true"
        assert page.locator("#periods button").first.get_attribute("aria-pressed") == "true"
        with page.expect_download() as report:
            page.click("#csv-world")
        with report.value.path().open() as handle:
            countries = list(csv.DictReader(handle))
        assert len(countries) == 8
        assert countries[0]["Received"] == "222807" and countries[-1]["Received"] == "83041"
        for width in (320, 390, 768, 1280):
            page.set_viewport_size({"width": width, "height": 880})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert page.locator("#countries .big").count() == 2
        assert not errors, errors
        browser.close()
    server.shutdown()
