-- Repositories that went silent for 14 days or more and then came back: the longest silence of each.
WITH ordered AS (
  SELECT
    repo.name AS repo,
    created_at,
    LAG(created_at) OVER (PARTITION BY repo.name ORDER BY created_at) AS previous
  FROM `githubarchive.month.{month}`
),
gaps AS (
  SELECT repo, previous AS went_quiet, created_at AS came_back,
         TIMESTAMP_DIFF(created_at, previous, SECOND) / 86400 AS silent_days
  FROM ordered
  WHERE previous IS NOT NULL
)
SELECT repo, went_quiet, came_back, ROUND(silent_days, 3) AS silent_days
FROM gaps
WHERE silent_days >= 14
QUALIFY ROW_NUMBER() OVER (PARTITION BY repo ORDER BY silent_days DESC) = 1
ORDER BY silent_days DESC, repo
