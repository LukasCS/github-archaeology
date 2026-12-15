GitHub Archaeology - BigQuery SQL over a month of GitHub's public event stream (GH Archive) | BigQuery Standard SQL, DuckDB, sqlglot, Python, GitHub Actions

- Wrote 7 BigQuery Standard SQL queries over GH Archive's event table, using JSON extraction, UNNEST of commit arrays, window functions with LAG and QUALIFY, and timestamp arithmetic, to find bot activity, push times, most starred repositories, pull request merge times and repositories that went silent and came back.
- Built a local test path that loads GH Archive's hourly files into a table with the BigQuery table's name and columns and runs the unchanged BigQuery SQL on DuckDB through sqlglot; on two real days of GH Archive (48 hourly files, 9,925,745 events, 5.05 GB gzipped) it ran all 7 queries in 461 s on a laptop, and a recount without SQL matched 6 of 6 result groups.
- Put real BigQuery behind a dry-run guard that prints the data each query would read and stops above a set limit, and wrote 11 end-to-end checks and 6 tests.

Skills: BigQuery (Standard SQL, JSON functions, window functions, dry runs), DuckDB, SQL translation, test data design, Python, CI.
