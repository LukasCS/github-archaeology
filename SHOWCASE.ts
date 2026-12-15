  {
    slug: 'github-archaeology',
    row: 24,
    skill: 'BigQuery',
    name: 'GitHub Archaeology',
    tagline: 'BigQuery SQL that digs through a month of GitHub events.',
    summary: [
      'Seven BigQuery Standard SQL queries over the GH Archive event table: bot activity, when people push code, the most starred repositories, how long merged pull requests waited, repositories that went silent for weeks and came back, commit message words and issue close times.',
      'So far it has only been tested on an invented month in the GH Archive file layout, because GH Archive and the BigQuery emulator image could not be reached where it was built: the unchanged BigQuery SQL ran on DuckDB through sqlglot, 529,139 events in 0.9 s for all 7 queries, every result equal to the generator\'s counts.',
    ],
    kinds: ['tool', 'learning'],
    stack: ['BigQuery Standard SQL', 'DuckDB', 'sqlglot', 'Python', 'GitHub Actions'],
    live: { url: 'https://lukascs.github.io/github-archaeology/', label: 'Open the report (invented sample)', embed: true },
    checks: ['11 of 11 checks on 112,159 invented events: loader columns, all 7 queries translated, 8 results equal to the generator, the report page filled.', '529,139-event sample: 8 of 8 results equal, 12 of 12 planted silent repositories found, all queries 0.9 s on 4 cores.', 'Not yet run on real GH Archive data, the BigQuery emulator or BigQuery.'],
    shots: [
      { file: 'github-archaeology-1', alt: 'Bar chart of the 12 repositories in the invented sample that went silent 14 days or more and then came back.' },
    ],
  },
