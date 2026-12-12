-- Sanity checks after loading. Run with: python -m src.run_sanity_checks
-- Each query is preceded by a "-- name:" line that is used as its title.

-- name: Row count per table
SELECT 'universities' AS table_name, COUNT(*) AS row_count FROM universities
UNION ALL SELECT 'reviews', COUNT(*) FROM reviews
UNION ALL SELECT 'review_sentiment', COUNT(*) FROM review_sentiment
UNION ALL SELECT 'review_topics', COUNT(*) FROM review_topics;

-- name: Top 10 universities by review count
SELECT u.name, u.state, COUNT(*) AS review_count,
       ROUND(AVG(r.rating), 2) AS avg_rating
FROM reviews r
JOIN universities u ON u.university_id = r.university_id
GROUP BY u.university_id, u.name, u.state
ORDER BY review_count DESC, u.name
LIMIT 10;

-- name: Orphan reviews (should be 0)
SELECT COUNT(*) AS orphan_reviews
FROM reviews r
LEFT JOIN universities u ON u.university_id = r.university_id
WHERE u.university_id IS NULL;

-- name: Date range and missing values in reviews
SELECT MIN(review_date) AS first_review,
       MAX(review_date) AS last_review,
       SUM(review_date IS NULL) AS missing_date,
       SUM(rating IS NULL) AS missing_rating,
       SUM(difficulty IS NULL) AS missing_difficulty
FROM reviews;

-- name: Reviews per university (min / avg / max)
SELECT MIN(c) AS min_reviews, ROUND(AVG(c), 1) AS avg_reviews, MAX(c) AS max_reviews
FROM (SELECT COUNT(*) AS c FROM reviews GROUP BY university_id) t;

-- name: Review text length (characters)
SELECT MIN(text_length) AS min_len, ROUND(AVG(text_length)) AS avg_len,
       MAX(text_length) AS max_len
FROM reviews;
