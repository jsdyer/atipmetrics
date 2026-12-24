# ATIP Metrics

<!-- coolcode:guide -->
How often did Ottawa close records requests on time? Compare 2024–25 with 2025–26 and choose “Leave it out” to see how Canada’s immigration department changes the answer.
With all offices included, the share fell from 78.0% to 55.6%. Without Immigration, Refugees and Citizenship Canada (IRCC), it rose from 64.5% to 67.9%. Try another office or switch to personal information requests.
Check the exact counts in Treasury Board’s workbooks, follow an office over time, or compare Canada with the UK.
<!-- /coolcode:guide -->

Compare federal institutions' reported Access to Information Act and Privacy Act request volumes, closures, timelines, and carryovers. The two laws stay separate and each institution page displays the available years. The table is searchable, sortable, linkable, and exportable as CSV.

## Can one office flip the trend?

[Leave out the immigration department](https://coolcode.ca/atipmetrics/#law=ati&year=2025-26&lens=others&focus=deadlines), then switch to **All offices** or **Just this office**. Of the federal government records requests closed in 2025–26, 75.7% were at IRCC. A busy office can change the direction of the overall trend because every closed request carries the same weight.

| Access to Information Act | 2023–24 on time / closed | 2024–25 on time / closed | 2025–26 on time / closed |
| --- | ---: | ---: | ---: |
| All reporting institutions | 191,061 / 252,406 | 167,800 / 215,029 | 80,785 / 145,233 |
| All except IRCC | 33,309 / 47,644 | 23,453 / 36,361 | 23,983 / 35,300 |
| IRCC alone | 157,752 / 204,762 | 144,347 / 178,668 | 56,802 / 109,933 |

[Try the preceding pair](https://coolcode.ca/atipmetrics/#law=ati&year=2024-25&lens=others&focus=deadlines). The pattern reversed then, too. From 2023–24 to 2024–25 the overall rate rose while the rate for other institutions fell.

Each grid represents 100% of the eligible closures for that fiscal year. A folder represents one percentage point rounded for display. The calculations divide the sum of on-time closures (section 4.6.1 for access to government records, 3.6.1 for personal information) by the sum of all closures (section 1.1) using the same offices. Rates appear to one decimal place. Percentage-point changes use unrounded rates. Office shares always use all eligible closures across the chosen Act, even with an office excluded from the grids.

A valid rate requires a positive number closed and an on-time count between zero and that number. Expand the source notes for exclusions and the two original Treasury Board workbooks. Each year uses its own reporting institutions. The comparison keeps the two Acts separate, matches exact names from the snapshot and never skips an intervening fiscal year. Closed files can include earlier requests. Extensions count toward the deadline. These figures cannot show whether someone received the requested records or explain a change.

The report filters and the comparison share the Act and end year. Search, scope and order apply to the reports below. **Trace this office** clears those filters, selects the most recent matching year of the pair and opens its on-time history. **Link to this comparison** gives the URL for the current pair, Act, office and selection. Earlier report links still work.

Run `node --test tests/deadline.test.mjs` for the snapshot, denominator and missing-data checks. The Pages build runs these tests against the checked-in snapshot before the normal data refresh.

## Visual comparisons

The ranking follows the filters and order above it. The history follows one exact institution name under one Act across all available fiscal years. Both views use the existing snapshot. Count bars share a zero baseline within each chart and rates use a fixed 100% scale. The URL saves the traced institution and measure separately from any open research profile. The example buttons reset the name filter and set the scope, ranking and history view while preserving the selected law and year.

Run `python tests/browser_smoke.py` with Playwright and Chromium installed to exercise filters, deep links, the two examples and mobile layout against the local snapshot. Push to main for the existing Pages build. No additional refresh job is required.

## Checking reported balances

[CRA access requests in 2024–25](https://coolcode.ca/atipmetrics/#law=ati&year=2024-25&trace=Canada+Revenue+Agency&check=1) reconcile at 1,068 + 2,207 − 2,155 = 1,120. The previous closing count of 1,066 is a separate comparison (+2 at opening). [IRCC](https://coolcode.ca/atipmetrics/#law=ati&year=2024-25&trace=Immigration+Refugees+and+Citizenship+Canada&check=1) reported 41,521 carried over against 41,510 calculated (+11).

The review list includes only institutions in the current selection with a nonzero difference. Each check uses the opening workload reported for that year. Cross-year comparisons require the exact institution name, the same Act and the immediately preceding fiscal year. Missing counts stay unavailable. The CSV adds calculated carryover, reported minus calculated, prior carryover and opening minus prior carryover. The figures cannot explain a difference. All charts and totals retain the published values.

## Data and local preview

Source: Treasury Board of Canada Secretariat, [Access to Information and Privacy Statistics](https://open.canada.ca/data/en/dataset/236294e1-bc74-486f-ab97-422227bc8832), [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada). The importer reads English XLSX workbooks from 2021–22 onwards. Institution trends use exact snapshot keys. The 2025–26 workbooks added a comma to “Immigration, Refugees and Citizenship Canada” and labelled National Defence “Department of National Defence”. Those two reviewed labels use the previous keys to keep histories and deep links intact. The snapshot keeps their original spellings under `sourceNames`, and the CSV includes “Institution in workbook”. A collision stops the import. Other changes of name can break a series. Rates are calculated from counts. Extensions allowed by law count toward the legislated timeline; a report with zero closed files has no computed rate.

```sh
python -m pip install openpyxl==3.1.5
python scripts/build.py
python -m http.server 8000
```

Deploy using the included Pages workflow. The build refreshes the official sources, with a checked snapshot available if the source is temporarily unavailable.

## Published institution histories

[Federal ATIP request statistics by institution](https://coolcode.ca/atipmetrics/records/) includes year-by-year tables for IRCC, CBSA, the RCMP and four additional histories. [Canada Revenue Agency](https://coolcode.ca/atipmetrics/records/cra/) breaks out the open files still within time. [National Defence](https://coolcode.ca/atipmetrics/records/dnd/) explains which files count for on-time closure. [Employment and Social Development Canada](https://coolcode.ca/atipmetrics/records/esdc/) checks the year-end change against the flow of requests. [Indigenous Services Canada](https://coolcode.ca/atipmetrics/records/isc/) compares the overdue share at successive year-ends.

The bars start at zero and use the largest annual open count for that institution as their maximum. The overdue share divides the late subset by the corresponding open count. Each profile links to the public summaries directory for that exact publisher. The register and the annual closure totals cover different populations. Each separates Access to Information Act and Privacy Act workloads and links to the published workbooks and interactive profile. The Pages build regenerates these pages and their sitemap from the deployed `data.json`, including when it uses the checked-in snapshot after a failed refresh. To build them offline, copy the snapshot to a clean site directory and run `python3 scripts/build_results.py site`.

For another comparable profile, check that the exact institution name is stable across the consecutive ATI workbooks. Verify the summaries publisher against the deployed research manifest and the ATIP institution directory. Add a distinct path and publisher to `PROFILES` in `scripts/build_results.py`, write the comparison in `read_change`, then link it from `index.html`. A missing ATI count, ambiguous name or invalid rate stops the build for review. Update the directory description, run `python3 -m unittest discover -s tests`, rebuild, and inspect the resulting history and sitemap before publishing.

## Institution research workspace

Select a reporting institution to open the research workspace below its annual workload. Filter both publication registers by topic or reference number and by the selected April–March fiscal year or all available dates. The summaries use completion months. Briefing titles use dates received. Privacy Act workload statistics are separate from these public disclosure registers. Each result links to the official record and the corresponding CoolCode explorer. Save up to 30 citations per institution in browser storage. Edit, copy, or download one request draft before opening the federal request portal.

The workspace matches normalized official names to unambiguous publisher IDs and uses a small set of verified display-name variants. Publishers are kept separate when a name does not resolve safely. A missing match or zero published results leaves open the possibility of other records. The index distinguishes released ATI packages from briefing titles. The latter identify potentially requestable records.

Data sources under the Open Government Licence – Canada include the [Completed Access to Information Request Summaries](https://open.canada.ca/data/en/dataset/0797e893-751e-4695-8229-a5066e4fe43c) and [Briefing Note Titles and Numbers](https://open.canada.ca/data/en/dataset/ee9bd7e8-90a5-45db-9287-85c8cf3589b6). GitHub Actions rebuilds the institution shards. For local testing, run `python3 scripts/build_research.py` after building or restoring `data.json`. Use `--ati` and `--briefings` to supply official files already downloaded.

<!-- schedule-reliability -->
## Schedule reliability

GitHub Actions schedules refreshes through [pages.yml](.github/workflows/pages.yml). GitHub can disable public schedules after 60 days of inactivity. The weekly [schedule guard](.github/workflows/schedule-guard.yml) asks GitHub to keep the listed workflows and the guard itself enabled. It can restore workflows disabled for inactivity, respects manual disables and never collects data.

The [CoolCode VPS watchdog](https://github.com/jsdyer/jsdyer.github.io/tree/main/services/refresh-watchdog) checks the central registry every five minutes. With GitHub App access, it can request an overdue run through GitHub Actions after a grace period. A dispatch alone does not confirm publication. Compare the [run history](https://github.com/jsdyer/atipmetrics/actions) with the published timestamps in the [target list](https://github.com/jsdyer/jsdyer.github.io/blob/main/services/refresh-watchdog/targets.json).
<!-- /schedule-reliability -->

## Canada and UK access workloads

[Compare 2021–2024 starts](https://coolcode.ca/atipmetrics/?view=international). Each annual bar divides total requests received into the selected body and all others. No interpolation between agency names. Canada uses April to March Access to Information Act counts only. UK calendar years cover monitored central bodies, including environmental information. Coverage, mandates and request rules differ. Omission of one organization is arithmetic and cannot identify a cause.

The fixed edition preserves these four reporting windows even as the Canadian dashboard advances. Adapted from Treasury Board data under the Open Government Licence – Canada and [Cabinet Office annual data](https://www.gov.uk/government/statistics/freedom-of-information-statistics-annual-2024), © Crown copyright under [OGL v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Each panel links its original workbook or CSV. Run `python scripts/compare.py` with this edition's data.json (or pass the UK CSV path). Adjust YEARS and UK only for reviewed annual editions. Check each source year and department alias, update the control totals, then run `python -m unittest discover -s tests`. The Pages workflow copies the approved comparison intact. It refreshes the regular Canadian dashboard independently.
