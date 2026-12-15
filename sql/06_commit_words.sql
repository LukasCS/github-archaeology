-- The first word of commit messages (fix, feat, docs ...), people and bots apart.
SELECT
  LOWER(REGEXP_EXTRACT(JSON_EXTRACT_SCALAR(commit, '$.message'), r'^([A-Za-z]+)')) AS first_word,
  COUNTIF(NOT ENDS_WITH(actor.login, '[bot]')) AS by_people,
  COUNTIF(ENDS_WITH(actor.login, '[bot]')) AS by_bots
FROM `githubarchive.month.{month}`,
  UNNEST(JSON_EXTRACT_ARRAY(payload, '$.commits')) AS commit
WHERE type = 'PushEvent'
GROUP BY first_word
ORDER BY by_people + by_bots DESC, first_word
LIMIT 25
