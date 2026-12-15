-- When people push code: commits by day of the week and hour (UTC). Bots are left out.
SELECT
  EXTRACT(DAYOFWEEK FROM created_at) AS weekday,
  EXTRACT(HOUR FROM created_at) AS hour,
  SUM(CAST(JSON_EXTRACT_SCALAR(payload, '$.size') AS INT64)) AS commits
FROM `githubarchive.month.{month}`
WHERE type = 'PushEvent' AND NOT ENDS_WITH(actor.login, '[bot]')
GROUP BY weekday, hour
ORDER BY weekday, hour
