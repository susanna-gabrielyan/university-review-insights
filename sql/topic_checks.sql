-- Checks for Day 3 (topics). Run with: python -m src.run_sanity_checks topic_checks.sql
-- A "strong" tag means a score of at least 0.7. Change 0.7 below if you want it stricter or looser.

-- name: How many reviews have a strong tag for each topic
SELECT topic, COUNT(*) AS reviews,
       ROUND(100 * COUNT(*) / (SELECT COUNT(*) FROM reviews), 1) AS percent_of_all_reviews
FROM review_topics
WHERE score >= 0.7
GROUP BY topic
ORDER BY reviews DESC;

-- name: Reviews that have no strong tag at all
SELECT COUNT(*) AS reviews_without_strong_tag
FROM reviews r
WHERE NOT EXISTS (
    SELECT 1 FROM review_topics t WHERE t.review_id = r.review_id AND t.score >= 0.7
);

-- name: Which topics are students negative about (share of negative reviews per topic)
SELECT t.topic, COUNT(*) AS reviews,
       ROUND(100 * AVG(s.label = 'negative'), 1) AS percent_negative
FROM review_topics t
JOIN review_sentiment s ON s.review_id = t.review_id
WHERE t.score >= 0.7
GROUP BY t.topic
ORDER BY percent_negative DESC;

-- name: Top 10 universities where the most reviews are about workload (at least 30 reviews)
SELECT u.name, u.state, COUNT(*) AS reviews,
       ROUND(100 * AVG(t.review_id IS NOT NULL), 1) AS percent_about_workload
FROM reviews r
JOIN universities u ON u.university_id = r.university_id
LEFT JOIN review_topics t
       ON t.review_id = r.review_id AND t.topic = 'workload' AND t.score >= 0.7
GROUP BY u.university_id, u.name, u.state
HAVING COUNT(*) >= 30
ORDER BY percent_about_workload DESC, reviews DESC
LIMIT 10;

-- name: Top 10 universities where the most reviews are about grading and exams (at least 30 reviews)
SELECT u.name, u.state, COUNT(*) AS reviews,
       ROUND(100 * AVG(t.review_id IS NOT NULL), 1) AS percent_about_grading
FROM reviews r
JOIN universities u ON u.university_id = r.university_id
LEFT JOIN review_topics t
       ON t.review_id = r.review_id AND t.topic = 'grading_exams' AND t.score >= 0.7
GROUP BY u.university_id, u.name, u.state
HAVING COUNT(*) >= 30
ORDER BY percent_about_grading DESC, reviews DESC
LIMIT 10;
