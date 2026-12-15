  {
    slug: 'github-archaeology',
    row: 24,
    skill: 'BigQuery',
    name: 'GitHub Archaeology',
    tagline: 'BigQuery SQL that digs through a month of GitHub events.',
    summary: [
      'Seven BigQuery Standard SQL queries over the GH Archive event table: bot activity, when people push code, the most starred repositories, how long merged pull requests waited, repositories that went silent for weeks and came back, commit message words and issue close times.',
      'The report shows two real days of GH Archive (10 and 11 September 2024, 9,925,745 events). The unchanged BigQuery SQL ran on DuckDB through sqlglot on a laptop, not on BigQuery, and a recount without SQL matched every checked result.',
    ],
    kinds: ['tool', 'learning'],
    stack: ['BigQuery Standard SQL', 'DuckDB', 'sqlglot', 'Python', 'GitHub Actions'],
    live: { url: 'https://lukascs.github.io/github-archaeology/', label: 'Open the report (two real days)', embed: true },
    checks: ['11 of 11 checks on 112,159 invented events: loader columns, all 7 queries translated, 8 results equal to the generator, the report page filled.', '529,139-event sample: 8 of 8 results equal, 12 of 12 planted silent repositories found, all queries 0.9 s on 4 cores.', 'Two real days (48 hourly files, 5.05 GB gzipped): 6 of 6 result groups equal to a recount without SQL. Not run on BigQuery or the BigQuery emulator.'],
    shots: [
      { file: 'github-archaeology-1', alt: 'The 20 repositories starred most on GitHub on 10 and 11 September 2024, from real GH Archive files.' },
    ],
  },
