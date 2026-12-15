# GitHub Archaeology

Seven SQL queries that dig through one month of GitHub's public event stream as GH Archive publishes it: what
kinds of events happen, when people push code, which repositories collect the most stars, how long merged pull
requests waited, which repositories went silent for weeks and then came back, what commit messages start with,
and whether busy repositories close issues faster.

> **Tested only on made-up sample data.** GH Archive's download site (data.gharchive.org) and the BigQuery
> emulator's container image could not be reached where this was built. So the queries ran against a local
> stand-in, DuckDB, on a month of invented events in the GH Archive file layout made by `ghdig/sample.py`. Every
> number in this README is about those invented events: it shows the queries and the loader work, and says nothing
> about real GitHub. The real-data runs are one command each (see "Run it on real data").

**Stand-in:** the queries ran on DuckDB 2.0.1 instead of BigQuery or the BigQuery emulator. The SQL files are
BigQuery Standard SQL and are not edited for DuckDB: `ghdig/engines.py` translates each one with sqlglot at run
time. On the emulator or on BigQuery the same files run as written; only the engine and endpoint change.

**See it:** `site/` is the report page. It reads `site/report.json`; the one in the repository is from the larger
sample (529,139 invented events) and says so at the top of the page.

![Repositories that went silent 14 days or more and came back, found in the sample](shots/3-dug-up.png)

## What it does

1. `ghdig/sample.py` makes a month (November 2026) of invented GitHub activity: users, repositories, pushes with
   commit messages, stars, forks, issues, pull requests, releases. It writes one gzipped JSON-lines file per hour,
   named like GH Archive's (`2026-11-01-0.json.gz` ... 720 files), with GH Archive's field names. It plants things
   for the queries to find: 12 repositories that go quiet for 15 to 20 days and then come back, three bot accounts
   (logins ending in `[bot]`) that push dependency updates, and issue close times that differ by repository size.
   It also writes `truth.json`, the counts it made, so every query result can be checked.
2. `ghdig/engines.py` loads the hourly files into a table named `githubarchive.month."202611"`, with the
   BigQuery table's columns (`type`, `public`, `payload` as a JSON string, `repo`, `actor`, `org`, `created_at`,
   `id`), so the BigQuery SQL needs no table renaming.
3. `sql/*.sql` are the queries, in BigQuery Standard SQL against `` `githubarchive.month.{month}` ``. They use
   BigQuery functions: `JSON_EXTRACT_SCALAR`, `JSON_EXTRACT_ARRAY` with `UNNEST`, `PARSE_TIMESTAMP`,
   `TIMESTAMP_DIFF`, `EXTRACT(DAYOFWEEK ...)`, `COUNTIF`, `ENDS_WITH`, `LAG` and `QUALIFY`.
4. `ghdig/dig.py` runs every query on the chosen engine and writes `site/report.json` for the page.

| Query | What it finds |
|---|---|
| `01_event_mix.sql` | events by type, and how many came from bot accounts |
| `02_push_clock.sql` | commits by people per weekday and hour (UTC) |
| `03_most_starred.sql` | the 20 repositories starred most that month |
| `04_merge_time.sql` | merged pull requests by time from opening to merge |
| `05_dug_up.sql` | repositories silent 14 days or more, then active again |
| `06_commit_words.sql` | first word of every commit message, people against bots |
| `07_issue_close_time.sql` | issue close time in busy repositories (300+ events) against smaller ones |

## Check it yourself

```
pip install -r requirements.txt
python tools/see_it_run.py      # about 10 seconds; exit 0 means every check passed
python -m pytest -q             # 6 tests
python tools/prove.py           # about 30 seconds; re-measures the numbers below
```

`see_it_run.py` makes 112,159 invented events, loads them, runs all 7 queries and compares each result with the
generator's counts. Its last run (Python 3.12.3, 4 cores):

```
PASS  loaded 112,159 events from 720 hourly files into githubarchive.month.202611 with the BigQuery table's 8 columns
PASS  all 7 queries are BigQuery SQL on `githubarchive.month.{month}` and translate to DuckDB
PASS  event mix: 112,159 events in 8 types, every type count equal to the generator's
PASS  bot events (logins ending in [bot]): 3,580, equal to the generator's
PASS  most starred: the same 20 repositories with the same star counts
PASS  merge time: 5,140 merged pull requests, all 4 waiting-time groups equal
PASS  dug up: 12 repositories silent 14+ days and then active again, the same repositories and silent days as the generator; all 12 planted ones found
PASS  commit words: 89,338 commit messages unpacked from the JSON payload, all 8 first-word counts equal
PASS  push clock: 85,758 commits by people spread over 168 weekday-and-hour cells
PASS  issue close time: 4,099 closed issues, equal to the generator's
PASS  the report page script fills all 10 parts of the page from report.json (Node, no browser)

11 of 11 checks passed in 7 s
```

## Measured on the larger sample

From `python tools/prove.py` (result in `tools/prove-result.json`), DuckDB 2.0.1, sqlglot 30.40.0, Python 3.12.3,
4 cores. All of it is invented data.

| | |
|---|---|
| Events | 529,139 by 6,000 invented users in 1,200 invented repositories |
| Files | 720 hourly files, 47.8 MB gzipped |
| Load into the table | 1.07 s |
| All 7 queries | 0.9 s together (the slowest, unpacking 417,299 commit messages from JSON, 0.615 s) |
| Checks against the generator's counts | 8 of 8 equal |
| Planted silent repositories found | 12 of 12 |
| Making the sample | 28.4 s |

These times are for a laptop-sized sample on DuckDB. They say nothing about how BigQuery performs on a real
month, which is far larger.

## Run it on real data

These have **not been run yet**. They need a machine that can reach GH Archive or Google Cloud.

**Local, free, on real hourly files.** Download some hours of a month from GH Archive into one folder, then:

```
python -m ghdig.dig --hours data/202409 --month 202409 --label "GH Archive, part of September 2024"
```

A whole month of hourly files is many gigabytes; a few days is enough to try it.

**BigQuery emulator, same SQL as written.** Start `ghcr.io/goccy/bigquery-emulator` with a project named `test`,
then:

```
pip install -r requirements-bigquery.txt
python -m ghdig.dig --engine emulator --endpoint http://localhost:9050 --project test --hours data/202409 --month 202409
```

The emulator stands in for the `githubarchive` project with its own, so the runner changes only the project name in
the table path.

**Real BigQuery, public `githubarchive` dataset. This costs money** past BigQuery's free monthly amount, so check
the current price first. Each query first does a dry run and prints how much data it would read; the runner stops
if any query would read more than `--max-gb`, and the default is 0, so nothing runs until you choose a limit.

```
python -m ghdig.dig --engine bigquery --project YOUR_GOOGLE_CLOUD_PROJECT --month 202409 --max-gb 50
```

**Pick a month before October 2025 for queries 02, 04 and 06.** GitHub announced that from 7 October 2025 the
events feed no longer carries commit details in push events and drops some pull request fields
([GitHub changelog, 8 August 2025](https://github.blog/changelog/2025-08-08-upcoming-changes-to-github-events-api-payloads/)).
GH Archive records that feed, so on later months `06_commit_words.sql` and `02_push_clock.sql` will probably find
no commits, and `04_merge_time.sql` may find no merge times. I have not checked which pull request fields were
dropped. The invented sample keeps the older, fuller payloads.

## Not run yet

- Real GH Archive files, the BigQuery emulator and real BigQuery: none could be reached where this was built.
- The GitHub Actions workflows (`tests`, `pages`): written, not run on GitHub.
- The report page in a browser: its script was run in Node against the real `report.json`; the pictures in
  `shots/` were drawn with matplotlib from the same outputs, not taken from a browser.

## Files

- `ghdig/sample.py` invented month of events and its true counts
- `ghdig/engines.py` DuckDB, emulator and BigQuery engines
- `ghdig/dig.py` runs every query, writes the report
- `ghdig/check.py` compares results with the true counts
- `sql/` the seven BigQuery SQL queries
- `tools/see_it_run.py`, `tools/prove.py`, `tools/shots.py`
- `tests/` 6 tests: repeatable sample, every query on the archive table, loader columns, all planted results found,
  real BigQuery stops at the dry-run limit, emulator table path
- `site/` report page

## Licence

MIT. The sample data is invented by `ghdig/sample.py`; no real GitHub data is in this repository.
