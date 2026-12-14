"""Render institution histories from the same Treasury Board snapshot as the app."""
from html import escape
import json
from pathlib import Path
from urllib.parse import urlencode
from xml.etree import ElementTree as ET

BASE = "https://coolcode.ca/atipmetrics/records/"
INSTITUTIONS = {
    "ircc/": ("IRCC", "Immigration, Refugees and Citizenship Canada"),
    "cbsa/": ("CBSA", "Canada Border Services Agency"),
    "rcmp/": ("RCMP", "Royal Canadian Mounted Police"),
}
LAWS = {"ati": "Access to Information Act", "privacy": "Privacy Act"}


def display_count(value):
    return "—" if value is None else f"{value:,}"


def display_year(value):
    first, second = value.split("-")
    return f"{first}–{second}"


def write_page(directory, path, heading, description, body):
    canonical = BASE + path
    report_dir = directory / path
    report_dir.mkdir(exist_ok=True)
    root = "../../" if path else "../"
    html = f"""<!doctype html>
<html lang="en-CA">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(heading)} · CoolCode</title>
  <meta name="description" content="{escape(description)}">
  <link rel="canonical" href="{canonical}">
  <link rel="stylesheet" href="{root}style.css">
  <script defer src="/assets/tool-finder.js" referrerpolicy="no-referrer"></script>
</head>
<body>
  <header class="masthead"><a href="https://coolcode.ca/">CoolCode</a><a href="{root}">ATIP Metrics</a></header>
  <main>
    <div class="intro"><h1>{escape(heading)}</h1><p>{escape(description)}</p></div>
    {body}
  </main>
</body>
</html>
"""
    (report_dir / "index.html").write_text(html, encoding="utf-8")
    return canonical


def normalized(name):
    return name.replace(",", "").casefold()


def workload_table(law, entries):
    rows = []
    for year, record, source in entries:
        _, received, previous, closed, carried, overdue, on_time = record
        rate = "—" if on_time is None or not closed else f"{on_time / closed:.1%}"
        cells = "".join(
            f"<td>{display_count(value)}</td>"
            for value in (received, previous, closed, carried, overdue)
        )
        check = urlencode({"law": law, "year": year, "trace": record[0], "check": 1})
        rows.append(
            f'<tr><th scope="row">{display_year(year)}</th>{cells}<td>{rate}</td>'
            f'<td><a href="{escape(source)}">XLSX</a> · <a href="../../#{escape(check)}">Check totals</a></td></tr>'
        )
    return f"""<section class="panel" aria-labelledby="{law}">
      <h2 id="{law}">{LAWS[law]}</h2>
      <div class="table-scroll" tabindex="0" role="region" aria-labelledby="{law}"><table>
        <thead><tr><th scope="col">Fiscal year</th><th scope="col">Received</th>
        <th scope="col">Open from prior year</th><th scope="col">Closed</th>
        <th scope="col">Open at year-end</th><th scope="col">Overdue at year-end</th>
        <th scope="col">Closed within timeline</th><th scope="col">Workbook</th></tr></thead>
        <tbody>{"".join(rows)}</tbody>
      </table></div>
    </section>"""


def institution_history(data, acronym, name):
    label = normalized(name)
    histories = {law: [] for law in LAWS}
    for year, workloads in sorted(data["years"].items(), reverse=True):
        for law, workload in workloads.items():
            record = next((row for row in workload["rows"] if normalized(row[0]) == label), None)
            if record is not None:
                histories[law].append((year, record, workload["source"]))
    if not histories["ati"]:
        return None

    latest_year, latest_row, _ = histories["ati"][0]
    first_year = histories["ati"][-1][0]
    source_name, received, _, closed, carried, overdue, _ = latest_row
    heading = f"{acronym} access to information request statistics"
    description = f"Annual request volumes, timelines and outstanding files at {name}, from Treasury Board of Canada Secretariat data."
    synopsis = f'In {display_year(latest_year)}, {acronym} reported <strong>{display_count(received)} new access requests</strong>, closed {display_count(closed)}, and carried {display_count(carried)} into the next fiscal year. Of the carried-over requests, {display_count(overdue)} were overdue.'
    tables = "".join(workload_table(law, entries) for law, entries in histories.items() if entries)
    query = urlencode({"law": "ati", "year": latest_year, "institution": source_name})
    claim = '<li><a href="/processinghistory/">Compare IRCC’s published immigration processing-time estimates</a> for visas and permits. Those estimates describe immigration applications.</li>' if acronym == "IRCC" else ""
    body = f"""
    <section class="panel"><h2>{escape(name)} at a glance</h2>
      <p>{synopsis}</p>
      <p>Available Access to Information Act results in this snapshot span {display_year(first_year)} through {display_year(latest_year)}. The exact reporting years appear below.</p>
      <p><a href="../../#{escape(query)}">Open {acronym} in the interactive comparison</a> · <a href="../">Compare institution histories</a></p>
    </section>
    {tables}
    <section class="panel sources"><h2>Read the figures and find related records</h2>
      <p>The fiscal year runs from April 1 to March 31. Closures can include requests from earlier years. “Closed within timeline” divides timely closures by all closures in the fiscal year and includes permitted extensions. Dashes indicate unavailable values or a rate with no closures. Institution-level totals cannot predict when an individual request will close.</p>
      <ul>
        <li><a href="/atip/">Search completed federal access requests</a> by subject.</li>
        <li><a href="/field-notes/finding-released-atip-records/">Field Note on finding released ATIP records</a></li>
        {claim}
      </ul>
      <p>The figures come from <a href="{escape(data["catalog"])}">Treasury Board of Canada Secretariat workbooks</a>. The workbook snapshot used here was prepared on <time datetime="{escape(data["built"])}">{escape(data["built"])}</time>.</p>
      <p>Contains information licensed under the <a href="https://open.canada.ca/en/open-government-licence-canada">Open Government Licence – Canada</a>.</p>
    </section>"""
    summary = f'{display_count(received)} new access requests in {display_year(latest_year)}'
    return heading, description, body, summary


def build_results(snapshot, output):
    data = json.loads(snapshot.read_text(encoding="utf-8"))
    directory = output / "records"
    directory.mkdir()
    links = []
    urls = []
    for path, (acronym, name) in INSTITUTIONS.items():
        report = institution_history(data, acronym, name)
        if report is None:
            continue
        heading, description, body, summary = report
        urls.append(write_page(directory, path, heading, description, body))
        links.append(f'<li><a href="{path}">{escape(heading)}</a> · {summary}</li>')
    if not links:
        raise ValueError("No selected institutions are present in the ATIP snapshot")
    description = "Compare annual federal access request volumes, closures and overdue files for IRCC, CBSA and the RCMP."
    body = f"""<section class="panel"><h2>Choose an institution</h2><ul>{"".join(links)}</ul>
      <p>Open any history for year-by-year counts and the underlying Treasury Board workbooks. Compare other federal institutions and choose a fiscal year in <a href="../">ATIP Metrics</a>.</p>
      <p><a href="/atip/">Search completed federal ATIP requests</a> · <a href="/field-notes/finding-released-atip-records/">Read the Field Note on released ATIP records</a></p>
    </section>"""
    urls.insert(0, write_page(directory, "", "Federal ATIP request statistics by institution", description, body))
    sitemap = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for url in urls:
        ET.SubElement(ET.SubElement(sitemap, "url"), "loc").text = url
    ET.ElementTree(sitemap).write(output / "sitemap.xml", encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Pages directory containing data.json")
    args = parser.parse_args()
    build_results(args.output / "data.json", args.output)
