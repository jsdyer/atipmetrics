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
# These histories have a complete, comparable run of annual ATI counts.
# Publisher IDs also identify the institution directories in the summaries explorer.
PROFILES = {
    "cra/": ("CRA", "Canada Revenue Agency", "cra-arc"),
    "dnd/": ("DND", "National Defence", "dnd-mdn"),
    "esdc/": ("ESDC", "Employment and Social Development Canada", "esdc-edsc"),
    "isc/": ("ISC", "Indigenous Services Canada", "isc-sac"),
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
  <link rel="icon" href="{root}records/folder.svg" type="image/svg+xml">
  <link rel="stylesheet" href="{root}style.css?v=histories">
  <script defer src="/assets/tool-finder.js" referrerpolicy="no-referrer"></script>
</head>
<body class="record-book">
  <header class="masthead"><a href="https://coolcode.ca/">CoolCode</a><a href="{root}">ATIP Metrics</a>
    {'<a href="../">All histories</a>' if path else ''}</header>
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
    columns = ["Received", "Open at start", "Closed", "Open at year-end", "Overdue at year-end", "Closed on time"]
    headers = "".join(f'<th scope="col">{column}</th>' for column in columns)
    rows = []
    for year, record, source in entries:
        _, received, previous, closed, carried, overdue, on_time = record
        rate = "—" if on_time is None or not closed else f"{on_time / closed:.1%}"
        values = [display_count(n) for n in (received, previous, closed, carried, overdue)]
        cells = "".join(
            f'<td data-label="{column}">{value}</td>'
            for column, value in zip(columns, [*values, rate])
        )
        check = urlencode({"law": law, "year": year, "trace": record[0], "check": 1})
        rows.append(
            f'<tr><th scope="row">{display_year(year)}</th>{cells}'
            f'<td data-label="Evidence"><span><a href="{escape(source)}" aria-label="{LAWS[law]} {year} workbook">XLSX</a> · '
            f'<a href="../../#{escape(check)}" aria-label="Check {LAWS[law]} {year} totals">Check totals</a></span></td></tr>'
        )
    return f"""<section class="panel" aria-labelledby="{law}">
      <h2 id="{law}">{LAWS[law]}</h2>
      <div class="table-scroll" tabindex="0" role="region" aria-labelledby="{law}"><table>
        <thead><tr><th scope="col">Fiscal year</th>{headers}<th scope="col">Evidence</th></tr></thead>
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
      <p>The fiscal year runs from April 1 to March 31. Closures can include requests from earlier years. “Closed on time” divides timely closures by all closures in the fiscal year and includes permitted extensions. Dashes indicate unavailable values or a rate with no closures. Institution-level totals cannot predict when an individual request will close.</p>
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


def change(before, after):
    if before == after:
        return "held steady"
    return f'{"rose" if after > before else "fell"} by {abs(after - before):,}'


def outstanding_chart(entries):
    peak = max(row[4] for _, row, _ in entries)
    first_year, first, _ = entries[-1]
    last_year, last, _ = entries[0]
    bars = []
    for year, row, _ in reversed(entries):
        total, late = row[4:6]
        bars.append(f"""<li>
          <span>{display_year(year)}</span>
          <span class="request-bar" aria-hidden="true"><i style="width:{late / peak:.4%}"></i><b style="width:{(total-late) / peak:.4%}"></b></span>
          <span class="bar-count"><strong>{late:,}</strong> of {total:,}</span>
        </li>""")
    return f"""<section class="panel outstanding">
      <h2>How many open files were overdue?</h2>
      <p class="key">Access requests at March 31 · <strong>Overdue</strong> and <b>still within time</b></p>
      <ul>{"".join(bars)}</ul>
      <p>From {display_year(first_year)} to {display_year(last_year)}, the number open {change(first[4], last[4])}.
      The overdue count {change(first[5], last[5])}. Stripes show requests beyond their legislated timeline.</p>
    </section>"""


def read_change(acronym, entries):
    _, row, _ = entries[0]
    prior_year, old, _ = entries[1]
    _, received, start, closed, carried, overdue, timely = row
    if acronym == "CRA":
        title = "What happened to the files still within time?"
        detail = (f'Of the open files, {old[4] - old[5]:,} were within time at the end of {display_year(prior_year)}, '
                  f'compared with {carried - overdue:,} a year later. Over the same period the overdue count '
                  f'{change(old[5], overdue)}. A change in the overall total can hide shifts between these two groups.')
    elif acronym == "DND":
        title = "Which requests count towards the on-time rate?"
        detail = (f'National Defence closed {timely:,} of {closed:,} access files on time ({timely / closed:.1%}), '
                  f'compared with {old[6]:,} of {old[3]:,} ({old[6] / old[3]:.1%}) the previous year. '
                  f'The {overdue:,} overdue files still open on March 31 are excluded from the latest on-time rate.')
    elif acronym == "ESDC":
        title = "How did closures compare with new requests?"
        flow = ('as many requests as it received' if closed == received else
                f'{abs(closed-received):,} {"more" if closed > received else "fewer"} requests than it received')
        detail = (f'ESDC closed {flow}. '
                  f'Comparing March to March, the number open {change(old[4], carried)}. '
                  f'The new workbook starts with {start:,} open requests. The preceding year ended with {old[4]:,}.')
    elif acronym == "ISC":
        title = "How did the mix of open requests change?"
        detail = (f'At Indigenous Services Canada, the overdue share of open files went from {old[5] / old[4]:.1%} '
                  f'to {overdue / carried:.1%} in one year. The number still within time went from '
                  f'{old[4] - old[5]:,} to {carried - overdue:,}. A single year-end count cannot tell us how long each request has been waiting.')
    else:
        raise ValueError(f'Add a reviewed comparison for {acronym}')
    return f'<section class="panel reading"><h2>{title}</h2><p>{detail}</p></section>'


def profile(data, acronym, name, publisher):
    if data['keys'] != ['received', 'previous', 'closed', 'carried', 'overdue', 'onTime']:
        raise ValueError('Unexpected workbook fields')
    histories = {law: [] for law in LAWS}
    for year, workloads in sorted(data['years'].items(), reverse=True):
        for law in LAWS:
            sheet = workloads[law]
            matches = [r for r in sheet['rows'] if r[0] == name]
            if len(matches) > 1:
                raise ValueError(f'Ambiguous {name} in {law} {year}')
            if matches:
                histories[law].append((year, matches[0], sheet['source']))
    entries = histories['ati']
    # Avoid silently joining a changed name, skipping a missing period or calculating
    # a rate from incomplete counts. Source totals need not perfectly reconcile.
    if len(entries) < 4 or len(entries) != len(data['years']):
        raise ValueError(f'Review coverage for {name}')
    for index, (year, row, _) in enumerate(entries):
        y = int(entries[0][0][:4]) - index
        if (year != f'{y}-{(y+1) % 100:02d}' or len(row) != 7
                or not all(type(n) is int and n >= 0 for n in row[1:])
                or not row[3] or not row[4] or row[5] > row[4] or row[6] > row[3]):
            raise ValueError(f'Review ATI figures for {name} in {year}')

    year, row, _ = entries[0]
    _, received, opened, closed, carried, overdue, _ = row
    prior_year, prior, _ = entries[1]
    month = f'March 31, {int(year[:4]) + 1}'
    start = display_year(entries[-1][0])
    end = display_year(year)
    title = f'{name} ({acronym}) access request backlog'
    description = (f'{acronym} had {carried:,} open access requests on {month}. '
                   f'Of these, {overdue:,} ({overdue/carried:.1%}) were overdue. '
                   f'Compare new requests and closures from {start} to {end}.')
    summary = f'{overdue:,} of {carried:,} open access requests overdue at the end of {end}'
    query = urlencode(dict(law='ati', year=year, institution=name, trace=name, view='backlog', q=name))
    check = urlencode(dict(law='ati', year=year, trace=name, check=1))
    calculated = opened + received - closed
    discrepancy = ('' if calculated == carried else
                   f' The workbook reports {carried:,} open, a difference of {carried-calculated:+,} from this calculation.')
    opening = (f'The opening count matches the {display_year(prior_year)} closing count.' if prior[4] == opened else
               f'The previous workbook ended with {prior[4]:,} open. The new one begins with {opened:,}, '
               f'a difference of {opened-prior[4]:+,}. The totals alone cannot explain that difference.')
    peers = ' · '.join(f'<a href="../{path}">{short}</a>' for path, (short, _, _) in PROFILES.items() if short != acronym)
    tables = ''.join(workload_table(law, items) for law, items in histories.items() if items)
    body = f"""
    <nav class="file-tabs" aria-label="In this record"><a href="#ati">Access figures</a>
      {'<a href="#privacy">Privacy figures</a>' if histories['privacy'] else ''}
      <a href="/atip/institutions/{publisher}/">Released {acronym} summaries</a></nav>
    <div class="file-spread">
      {outstanding_chart(entries)}
      {read_change(acronym, entries)}
    </div>
    <section class="panel balance-note">
      <h2>Where did the {end} total come from?</h2>
      <p class="calculation"><span>{opened:,} open at start</span> <span>+ {received:,} received</span>
        <span>− {closed:,} closed</span> <strong>= {calculated:,} calculated</strong></p>
      <p>{opening}{discrepancy} The tables keep the published counts.</p>
      <p><a href="../../#{escape(check)}">Check these totals in ATIP Metrics</a> ·
         <a href="../../#{escape(query)}">Explore {acronym} and export the filtered figures</a></p>
    </section>
    <p class="table-guide">Each fiscal year runs from April 1 to March 31. Closures can include earlier requests.
      “Closed on time” divides timely closures by all closures under the same Act, including permitted extensions.
      A dash means the count or rate is unavailable. Keep the two Acts separate when comparing workloads.</p>
    {tables}
    <section class="panel sources">
      <h2>Find records and check the sources</h2>
      <p><a href="/atip/institutions/{publisher}/">Browse completed {acronym} access request summaries</a>
      to look for a record that has already been released. These summaries cover public releases and cannot be used
      to count all closed files or predict an individual response date.</p>
      <p>Source · <a href="{escape(data['catalog'])}">Treasury Board of Canada Secretariat</a>, section 1.1 for closed requests, 4.6.1 for timely access closures and 3.6.1 for timely privacy closures.
      Snapshot prepared <time datetime="{escape(data['built'])}">{escape(data['built'])}</time>. Each XLSX link opens the annual workbook for that Act.</p>
      <p>Contains information licensed under the <a href="https://open.canada.ca/en/open-government-licence-canada">Open Government Licence – Canada</a>.</p>
      <nav aria-label="Other institutions">Other histories · {peers} · <a href="../">Full directory</a></nav>
    </section>"""
    return title, description, body, summary


def build_results(snapshot, output):
    data = json.loads(snapshot.read_text(encoding="utf-8"))
    directory = output / "records"
    directory.mkdir()
    (directory / "folder.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
        '<rect width="32" height="32" fill="#112d43" rx="6"/>'
        '<path d="M3 7h10l3 3h13v16H3z" fill="#f3d398"/>'
        '<path d="M6 11h20v10H6z" fill="#fffdf8"/><path d="M8 13h12v2H8z" fill="#112d43"/>'
        '<path d="M3 17h26v9H3z" fill="#eeb769"/><path d="M15 19h11v4H15z" fill="#a1351f"/></svg>',
        encoding="utf-8")
    links = []
    urls = []
    if INSTITUTIONS.keys() & PROFILES.keys():
        raise ValueError("Duplicate history route")
    for path, (acronym, name) in INSTITUTIONS.items():
        report = institution_history(data, acronym, name)
        if report is None:
            continue
        heading, description, body, summary = report
        urls.append(write_page(directory, path, heading, description, body))
        links.append(f'<li><a href="{path}">{escape(heading)}</a> · {summary}</li>')
    for path, (acronym, name, publisher) in PROFILES.items():
        heading, description, body, summary = profile(data, acronym, name, publisher)
        urls.append(write_page(directory, path, heading, description, body))
        links.append(f'<li><a href="{path}">{escape(heading)}</a> · {summary}</li>')
    description = "Compare annual federal access request volumes, closures and overdue files for CRA, National Defence, ESDC, Indigenous Services Canada, IRCC, CBSA and the RCMP."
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
