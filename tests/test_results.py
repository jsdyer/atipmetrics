"""Regression checks over the actual institution histories and release inputs."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

from scripts.build import snapshot_entry
from scripts.build_results import BASE, PROFILES, build_results, profile

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "data.json"


class Histories(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name)
        # Retain the 2024–25 regression cases independently of later releases.
        self.latest = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
        self.data = {**self.latest, "years": {k:v for k,v in self.latest["years"].items() if k <= "2024-25"}}
        fixture = self.out / "historical.json"
        fixture.write_text(json.dumps(self.data))
        build_results(fixture, self.out)

    def page(self, path=""):
        return (self.out / "records" / path / "index.html").read_text(encoding="utf-8")

    def test_routes_and_evidence(self):
        routes = ["", "cbsa/", "ircc/", "rcmp/", "cra/", "dnd/", "esdc/", "isc/"]
        urls = [node.text for node in ET.parse(self.out / "sitemap.xml").findall(".//{*}loc")]
        self.assertCountEqual(urls, [BASE + path for path in routes])
        home = (ROOT / "index.html").read_text(encoding="utf-8")
        for path, (_, name, publisher) in PROFILES.items():
            page = self.page(path)
            self.assertIn(f'href="./records/{path}"', home)
            self.assertIn(f'href="{path}"', self.page())
            self.assertIn(f'href="/atip/institutions/{publisher}/"', page)
            self.assertIn(f'rel="canonical" href="{BASE + path}"', page)
            self.assertEqual(page.count("<h1>"), 1)
            self.assertIn("<h1>" + name, page)
            self.assertEqual(page.count('/assets/tool-'), 1)
            self.assertIn('rel="icon"', page)
            self.assertNotIn('noindex', page)
            self.assertIn('view=backlog', page)
            self.assertIn('check=1', page)
            for year, sheets in self.data["years"].items():
                for law in ("ati", "privacy"):
                    self.assertIn(sheets[law]["source"], page)
                    self.assertIn(f'law={law}&amp;year={year}', page)

    def test_annual_counts_and_separate_denominators(self):
        self.assertIn("640 (57.1%) were overdue", self.page("cra"))
        self.assertIn("1,068 open at start", self.page("cra"))
        self.assertIn("a difference of +2", self.page("cra"))
        dnd = self.page("dnd")
        self.assertIn("2,069 (89.4%) were overdue", dnd)
        self.assertIn("974 of 2,218 access files on time (43.9%)", dnd)
        self.assertIn("70.9% to 60.3%", self.page("isc"))
        esdc = self.page("esdc")
        self.assertIn("63 more requests than it received", esdc)
        self.assertIn("the number open fell by 29", esdc)
        self.assertIn("a difference of +34", esdc)

    def test_reported_carryover_survives_balance_difference(self):
        row = self.cra()
        row[4] += 3
        _, description, html, _ = profile(self.data, *PROFILES["cra/"])
        self.assertIn("1,123 open", description)
        self.assertIn("1,120 calculated", html)
        self.assertIn("a difference of +3 from this calculation", html)

    def cra(self):
        return next(r for r in self.data["years"]["2024-25"]["ati"]["rows"]
                    if r[0] == "Canada Revenue Agency")

    def test_reject_ambiguous_or_impossible_series(self):
        row = self.cra()
        for column, value in [(0, "Alternate name"), (1, None), (4, 0), (5, row[4] + 1), (6, row[3] + 1)]:
            original = row[column]
            row[column] = value
            with self.assertRaises(ValueError):
                profile(self.data, *PROFILES["cra/"])
            row[column] = original
        self.data["years"]["2024-25"]["ati"]["rows"].append(row)
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            profile(self.data, *PROFILES["cra/"])

    def test_roll_forward_and_gap(self):
        years = self.data["years"]
        years["2025-26"] = years["2024-25"]
        _, description, html, _ = profile(self.data, *PROFILES["esdc/"])
        self.assertIn("March 31, 2026", description)
        self.assertIn("the number open held steady", html)
        del years["2023-24"]
        with self.assertRaisesRegex(ValueError, "Review ATI figures"):
            profile(self.data, *PROFILES["esdc/"])

    def test_reviewed_labels_keep_the_original_workbook_spelling(self):
        for law in ("ati","privacy"):
            report = self.latest["years"]["2025-26"][law]
            labels = report["sourceNames"]
            self.assertEqual(labels["National Defence"], "Department of National Defence")
            self.assertEqual(labels["Immigration Refugees and Citizenship Canada"],
                             "Immigration, Refugees and Citizenship Canada")
            raw = [[labels.get(name,name),*counts] for name,*counts in report["rows"]]
            self.assertEqual(snapshot_entry(raw,report["source"]), report)
            with self.assertRaisesRegex(ValueError, "Ambiguous institution"):
                snapshot_entry(raw + [["National Defence",0,0,0,0,0,0]],report["source"])
        (self.out / "latest").mkdir()
        latest = self.out / "release.json"
        latest.write_text(json.dumps({**self.latest, "years":{k:v for k,v in self.latest["years"].items() if k <= "2025-26"}}))
        build_results(latest, self.out / "latest")
        page = (self.out / "latest/records/dnd/index.html").read_text()
        self.assertIn("2025–26", page)
        self.assertIn("1,240 of 2,617", page)
