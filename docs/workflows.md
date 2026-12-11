# Workflows

Seven GitHub Actions workflows live in `.github/workflows/`. Every action
below was verified against its real repository and current major version
before shipping (checked 2026-12-09; link checker added
2026-12-11). Actions are pinned to major versions and moved by
Dependabot's grouped monthly PRs rather than pinned to SHAs;
jobs carry `timeout-minutes` and checkouts use
`persist-credentials: false`.

## CI (`ci.yml`)

Runs on pushes to `main` and pull requests: ruff, pytest, the standalone
data validator, generated-data sync check, and a JS syntax check. This is
the same gate described in the README's Development section.

## Pages (`pages.yml`)

Deploys the static site to GitHub Pages on pushes to `main`, as three
separate jobs — **validate → build → deploy**. The split is deliberate: a
single job that uploads the Pages artifact and deploys it in the same job
can hit a transient where `deploy-pages` cannot see an artifact that
uploaded fine moments earlier. Split, a failed deploy job can simply be
re-run on its own. If a re-run reports multiple `github-pages` artifacts
on the run, delete all of them first, then re-run the failed job (or push
a fresh commit).

One-time setup: repo **Settings → Pages → Build and deployment → Source:
GitHub Actions**.

## Release (`release.yml`)

Runs on `v*.*.*` tags. The verify job checks the tag against the newest
`CHANGELOG.md` heading and re-runs the full gate; the release job then
publishes a source zip (`git archive` of the tagged tree) plus
`SHA256SUMS.txt`. Cut an `-rc.N` pre-release tag first to prove the
workflow, then tag the release on the same commit.

## Actions used

| Action | Vendor | Link | Typical usage |
| --- | --- | --- | --- |
| `actions/checkout@v7` | GitHub (actions) | https://github.com/actions/checkout | Checks out the repository onto the runner; the first step of nearly every job. |
| `actions/setup-python@v7` | GitHub (actions) | https://github.com/actions/setup-python | Installs a pinned Python version (3.12 here) for tests and data tools. |
| `actions/configure-pages@v6` | GitHub (actions) | https://github.com/actions/configure-pages | Reads the repo's Pages configuration and prepares the build for deployment. |
| `actions/upload-pages-artifact@v5` | GitHub (actions) | https://github.com/actions/upload-pages-artifact | Packages the built `_site/` directory as the `github-pages` artifact the deploy job publishes. |
| `actions/deploy-pages@v5` | GitHub (actions) | https://github.com/actions/deploy-pages | Deploys the uploaded Pages artifact to GitHub Pages; runs in its own job (see above). |
| `softprops/action-gh-release@v3` | softprops (community) | https://github.com/softprops/action-gh-release | Creates the GitHub Release for a tag and attaches the source zip + checksums. |

Dependabot (`.github/dependabot.yml`) checks both the `github-actions`
and `pip` (dev tools) ecosystems monthly, grouped into one PR per
ecosystem so coupled actions move together.

## Check for rate updates (`check-updates.yml`)

Weekly (Mondays 14:17 UTC) plus manual dispatch. Runs
`tools/check_for_updates.py` against Virginia Tax's published rate table
and compares it with `data/rates.csv`. No change: green run with a step
summary. Change/parse/fetch failure: opens or updates one tracking issue
(stable title, searched first via the `gh` CLI preinstalled on
GitHub-hosted runners — no extra action needed) with findings and the
manual verification checklist. Least-privilege permissions
(`contents: read`, `issues: write`); it never edits data or opens a
rate-changing PR. See [updating-rates.md](updating-rates.md).

## Check for fiscal updates (`check-fiscal-updates.yml`)

Monthly on the 3rd at 14:17 UTC in November–February (when Virginia
Tax's annual report for the fiscal year ended June 30 has
historically appeared) plus manual dispatch. Runs
`tools/check_fiscal_updates.py` against the
[annual-reports index](https://www.tax.virginia.gov/annual-reports)
and compares the newest report with `data/fiscal_history.csv`. No new
report: green run with a step summary. New report: downloads the
Excel edition, parses Tables 4.1/4.3 with a stdlib-only xlsx reader,
and opens or updates one tracking issue (stable title, searched first
via the `gh` CLI preinstalled on GitHub-hosted runners — no extra
action needed) with the proposed CSV row, year-over-year diff, and
the manual verification checklist, including refreshing the
spending-details sources. Parse/fetch failures take the same issue
path. Least-privilege permissions (`contents: read`, `issues:
write`); it never edits data or opens a figure-changing PR. See
[updating-fiscal-data.md](updating-fiscal-data.md).

## Check for data updates (`check-data-updates.yml`)

Monthly on the 10th at 14:17 UTC (offset from the fiscal checker's
3rd) plus manual dispatch. Runs `tools/check_data_updates.py`
against the annual context-layer sources — the
[VDOE Superintendent's Annual Report page](https://www.doe.virginia.gov/data-policy-funding/data-reports/statistics-reports/superintendent-s-annual-report)
(schools), the
[APA local-government landing page](https://www.apa.virginia.gov/local-government)
(local government; it links the latest Comparative Report), and the
VDOT SYIP ArcGIS FeatureServer behind data.virginia.gov dataset
`ste-vdot-syip-apprvd-sum` (transportation), and the Virginia Open
Data Portal CKAN catalog (Virginia Tax taxable sales by locality),
plus next-year existence probes for the Department of Accounts
ACFR index page (state General Fund), the BLS OEWS wage table, and
the Census cartographic boundary file (NCES CCD and VDOE
nutrition eligibility ride the schools checklist) — and compares
each with
the vintage recorded in `data/source_metadata.json`. No change:
green run with a step summary. A newer school year, a different
Comparative Report id (new fiscal year or further amended report),
a SYIP re-publication (last-edit date, project count, or program
year moved — refreshing the plan datasets and the expended-to-date
snapshot together), or a newer annual taxable-sales workbook (quarterly-only
years are informational), or a newly published ACFR opens
or updates one tracking issue (stable title,
searched first via the `gh` CLI preinstalled on GitHub-hosted
runners — no extra action needed) listing what moved plus the
per-source refresh checklist. Parse/fetch failures take the same
issue path; doe.virginia.gov bot-blocks some datacenter IPs with
HTTP 403, which lands there as a manual-check reminder.
Least-privilege permissions (`contents: read`, `issues: write`); it
never edits data or opens a figure-changing PR. See
[updating-data.md](updating-data.md).

## Check external links (`check-links.yml`)

Monthly on the 17th at 14:17 UTC plus manual dispatch. Runs
`tools/check_links.py` over every https URL in `index.html`,
`README.md`, and `docs/*.md` (deduped, HEAD with ranged-GET
fallback). Allowlisted bot-blocked hosts (`www.doe.virginia.gov`,
`data.virginia.gov`, `www.bls.gov` — see `BLOCK_ALLOWLIST` in the
checker, with per-host reasons) report as verify-by-hand, not
breakage. Broken links open or update one tracking issue
("External link check: action needed"); exit 2 = broken links,
3 = extraction failure. Least-privilege permissions
(`contents: read`, `issues: write`); it never edits files. A
checker crash before writing findings still opens the issue
(the workflow synthesizes a findings file), as in the other
three checkers.
