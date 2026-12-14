-- Day 4: questions answered with SQL. Run with: python -m src.run_analysis
-- Each query starts with a "-- name:" line, used as its title and as the CSV file name.
-- A topic counts as "strong" when its score is at least 0.7.
-- University / department / state comparisons only include groups with enough
-- reviews, so a few reviews cannot produce a misleading ranking.

-- name: 01 Sentiment by year
SELECT YEAR(r.review_date) AS review_year,
       COUNT(*) AS reviews,
       ROUND(100 * AVG(s.label = 'positive'), 1) AS pct_positive,
       ROUND(100 * AVG(s.label = 'negative'), 1) AS pct_negative,
       ROUND(AVG(r.rating), 2) AS avg_rating
FROM reviews r
JOIN review_sentiment s ON s.review_id = r.review_id
WHERE r.review_date IS NOT NULL
GROUP BY YEAR(r.review_date)
HAVING COUNT(*) >= 100
ORDER BY review_year;

-- name: 02 Do harder courses get worse reviews
SELECT r.difficulty,
       COUNT(*) AS reviews,
       ROUND(AVG(r.rating), 2) AS avg_rating,
       ROUND(100 * AVG(s.label = 'positive'), 1) AS pct_positive,
       ROUND(100 * AVG(s.label = 'negative'), 1) AS pct_negative
FROM reviews r
JOIN review_sentiment s ON s.review_id = r.review_id
WHERE r.difficulty IS NOT NULL
GROUP BY r.difficulty
ORDER BY r.difficulty;

-- name: 03 Topics in negative vs positive reviews
WITH totals AS (
    SELECT label, COUNT(*) AS n FROM review_sentiment GROUP BY label
)
SELECT t.topic,
       ROUND(100 * SUM(s.label = 'negative') / (SELECT n FROM totals WHERE label = 'negative'), 1)
           AS pct_of_negative_reviews,
       ROUND(100 * SUM(s.label = 'positive') / (SELECT n FROM totals WHERE label = 'positive'), 1)
           AS pct_of_positive_reviews,
       ROUND(100 * SUM(s.label = 'negative') / (SELECT n FROM totals WHERE label = 'negative')
           - 100 * SUM(s.label = 'positive') / (SELECT n FROM totals WHERE label = 'positive'), 1)
           AS difference
FROM review_topics t
JOIN review_sentiment s ON s.review_id = t.review_id
WHERE t.score >= 0.7
GROUP BY t.topic
ORDER BY difference DESC;

-- name: 04 Review length by sentiment
SELECT s.label,
       COUNT(*) AS reviews,
       ROUND(AVG(r.text_length)) AS avg_characters,
       ROUND(100 * AVG(r.text_length < 50), 1) AS pct_short_reviews
FROM reviews r
JOIN review_sentiment s ON s.review_id = r.review_id
GROUP BY s.label
ORDER BY avg_characters DESC;

-- name: 05 When the stars and the text disagree
SELECT CASE
           WHEN r.rating >= 4.5 AND s.label = 'negative' THEN 'high stars, negative text'
           WHEN r.rating <= 1.5 AND s.label = 'positive' THEN 'low stars, positive text'
       END AS mismatch,
       COUNT(*) AS reviews,
       ROUND(100 * COUNT(*) / (SELECT COUNT(*) FROM review_sentiment), 1) AS pct_of_all_reviews
FROM reviews r
JOIN review_sentiment s ON s.review_id = r.review_id
WHERE (r.rating >= 4.5 AND s.label = 'negative')
   OR (r.rating <= 1.5 AND s.label = 'positive')
GROUP BY mismatch
ORDER BY reviews DESC;

-- name: 06 Examples of 5-star reviews the model calls negative
SELECT r.rating, ROUND(s.score, 2) AS model_confidence,
       LEFT(r.review_text, 140) AS review_start
FROM reviews r
JOIN review_sentiment s ON s.review_id = r.review_id
WHERE r.rating = 5 AND s.label = 'negative'
ORDER BY s.score DESC
LIMIT 8;

-- name: 07 Most positive departments (at least 100 reviews)
SELECT r.department,
       COUNT(*) AS reviews,
       ROUND(AVG(r.rating), 2) AS avg_rating,
       ROUND(100 * AVG(s.label = 'positive'), 1) AS pct_positive
FROM reviews r
JOIN review_sentiment s ON s.review_id = r.review_id
WHERE r.department IS NOT NULL
GROUP BY r.department
HAVING COUNT(*) >= 100
ORDER BY pct_positive DESC
LIMIT 10;

-- name: 08 Least positive departments (at least 100 reviews)
SELECT r.department,
       COUNT(*) AS reviews,
       ROUND(AVG(r.rating), 2) AS avg_rating,
       ROUND(100 * AVG(s.label = 'positive'), 1) AS pct_positive
FROM reviews r
JOIN review_sentiment s ON s.review_id = r.review_id
WHERE r.department IS NOT NULL
GROUP BY r.department
HAVING COUNT(*) >= 100
ORDER BY pct_positive ASC
LIMIT 10;

-- name: 09 Sentiment by state (at least 300 reviews)
SELECT u.state,
       COUNT(*) AS reviews,
       ROUND(AVG(r.rating), 2) AS avg_rating,
       ROUND(100 * AVG(s.label = 'positive'), 1) AS pct_positive
FROM reviews r
JOIN universities u ON u.university_id = r.university_id
JOIN review_sentiment s ON s.review_id = r.review_id
WHERE u.state <> ''
GROUP BY u.state
HAVING COUNT(*) >= 300
ORDER BY pct_positive DESC;

-- name: 10 Most polarizing universities (at least 30 reviews)
SELECT u.name, u.state,
       COUNT(*) AS reviews,
       ROUND(AVG(r.rating), 2) AS avg_rating,
       ROUND(STDDEV_POP(r.rating), 2) AS rating_spread,
       ROUND(100 * AVG(r.rating >= 4.5), 1) AS pct_5_star,
       ROUND(100 * AVG(r.rating <= 1.5), 1) AS pct_1_star
FROM reviews r
JOIN universities u ON u.university_id = r.university_id
WHERE r.rating IS NOT NULL
GROUP BY u.university_id, u.name, u.state
HAVING COUNT(*) >= 30
ORDER BY rating_spread DESC
LIMIT 10;

-- name: 11 What happens when students use these words
SELECT w.word,
       COUNT(*) AS reviews,
       ROUND(AVG(r.rating), 2) AS avg_rating,
       ROUND(100 * AVG(s.label = 'positive'), 1) AS pct_positive
FROM (
    SELECT 'boring' AS word UNION ALL SELECT 'funny' UNION ALL SELECT 'rude'
    UNION ALL SELECT 'helpful' UNION ALL SELECT 'curve' UNION ALL SELECT 'easy a'
    UNION ALL SELECT 'textbook' UNION ALL SELECT 'extra credit'
    UNION ALL SELECT 'group project' UNION ALL SELECT 'online'
) AS w
JOIN reviews r ON r.review_text LIKE CONCAT('%', w.word, '%')
JOIN review_sentiment s ON s.review_id = r.review_id
GROUP BY w.word
ORDER BY pct_positive DESC;
