GitHub Archaeology - BigQuery SQL over a month of GitHub's public event stream (GH Archive) | BigQuery Standard SQL, DuckDB, sqlglot, Python, GitHub Actions

- Wrote 7 BigQuery Standard SQL queries over GH Archive's event table, using JSON extraction, UNNEST of commit arrays, window functions with LAG and QUALIFY, and timestamp arithmetic, to find bot activity, push times, most starred repositories, pull request merge times and repositories that went silent and came back.
- Built a local test path that loads GH Archive's hourly files into a table with the BigQuery table's name and columns and runs the unchanged BigQuery SQL on DuckDB through sqlglot; on a 529,139-event invented month it loaded in 1.07 s and ran all 7 queries in 0.9 s, with 8 of 8 results equal to the generator's counts and all 12 planted silent repositories found.
- Put real BigQuery behind a dry-run guard that prints the data each query would read and stops above a set limit, and wrote 11 end-to-end checks and 6 tests.

Skills: BigQuery (Standard SQL, JSON functions, window functions, dry runs), DuckDB, SQL translation, test data design, Python, CI.

Note: so far tested only on invented sample data, not on real GH Archive data.
