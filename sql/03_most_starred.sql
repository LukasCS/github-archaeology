-- The 20 repositories that got the most new stars this month.
SELECT
  repo.name AS repo,
  COUNT(*) AS stars,
  COUNT(DISTINCT actor.login) AS people
FROM `githubarchive.month.{month}`
WHERE type = 'WatchEvent'
GROUP BY repo
ORDER BY stars DESC, repo
LIMIT 20
