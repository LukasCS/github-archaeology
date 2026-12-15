-- How long merged pull requests waited, from opening to merge.
WITH merged AS (
  SELECT
    TIMESTAMP_DIFF(
      PARSE_TIMESTAMP('%Y-%m-%dT%H:%M:%SZ', JSON_EXTRACT_SCALAR(payload, '$.pull_request.merged_at')),
      PARSE_TIMESTAMP('%Y-%m-%dT%H:%M:%SZ', JSON_EXTRACT_SCALAR(payload, '$.pull_request.created_at')),
      MINUTE) / 60 AS hours
  FROM `githubarchive.month.{month}`
  WHERE type = 'PullRequestEvent'
    AND JSON_EXTRACT_SCALAR(payload, '$.action') = 'closed'
    AND JSON_EXTRACT_SCALAR(payload, '$.pull_request.merged') = 'true'
)
SELECT
  CASE
    WHEN hours < 1 THEN 'under 1 hour'
    WHEN hours < 24 THEN '1 to 24 hours'
    WHEN hours < 168 THEN '1 to 7 days'
    ELSE 'over 7 days'
  END AS waited,
  COUNT(*) AS pull_requests,
  ROUND(AVG(hours), 2) AS average_hours
FROM merged
GROUP BY waited
ORDER BY MIN(hours)
