-- How much of each kind of event, and how much of it comes from bot accounts.
SELECT
  type,
  COUNT(*) AS events,
  COUNTIF(ENDS_WITH(actor.login, '[bot]')) AS bot_events,
  COUNT(DISTINCT actor.login) AS actors,
  COUNT(DISTINCT repo.name) AS repos
FROM `githubarchive.month.{month}`
GROUP BY type
ORDER BY events DESC, type
