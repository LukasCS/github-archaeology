-- Closed issues: how long they stayed open, for small and busy repositories.
WITH busy AS (
  SELECT repo.name AS repo, COUNT(*) >= 300 AS is_busy
  FROM `githubarchive.month.{month}`
  GROUP BY repo
),
closed AS (
  SELECT
    repo.name AS repo,
    TIMESTAMP_DIFF(
      PARSE_TIMESTAMP('%Y-%m-%dT%H:%M:%SZ', JSON_EXTRACT_SCALAR(payload, '$.issue.closed_at')),
      PARSE_TIMESTAMP('%Y-%m-%dT%H:%M:%SZ', JSON_EXTRACT_SCALAR(payload, '$.issue.created_at')),
      MINUTE) / 60 AS hours
  FROM `githubarchive.month.{month}`
  WHERE type = 'IssuesEvent' AND JSON_EXTRACT_SCALAR(payload, '$.action') = 'closed'
)
SELECT
  IF(b.is_busy, 'busy (300+ events)', 'smaller') AS repositories,
  COUNT(*) AS closed_issues,
  ROUND(AVG(c.hours), 1) AS average_hours,
  COUNTIF(c.hours < 24) AS closed_within_a_day
FROM closed AS c
JOIN busy AS b USING (repo)
GROUP BY repositories
ORDER BY repositories
