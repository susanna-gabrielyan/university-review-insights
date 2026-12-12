-- Checks for Day 2 (sentiment). Run with: python -m src.run_sanity_checks sentiment_checks.sql

-- name: How many reviews got each label
SELECT label, COUNT(*) AS reviews,
       ROUND(100 * COUNT(*) / (SELECT COUNT(*) FROM review_sentiment), 1) AS percent
FROM review_sentiment
GROUP BY label
ORDER BY reviews DESC;

-- name: Average star rating per label (positive should be highest)
SELECT s.label, COUNT(*) AS reviews, ROUND(AVG(r.rating), 2) AS avg_star_rating
FROM review_sentiment s
JOIN reviews r ON r.review_id = s.review_id
GROUP BY s.label
ORDER BY avg_star_rating DESC;

-- name: Reviews without a sentiment (should be 0 after a full run)
SELECT COUNT(*) AS missing_sentiment
FROM reviews r
LEFT JOIN review_sentiment s ON s.review_id = r.review_id
WHERE s.review_id IS NULL;

-- name: Top 10 universities by share of positive reviews (at least 30 reviews)
SELECT u.name, u.state, COUNT(*) AS reviews,
       ROUND(100 * AVG(s.label = 'positive'), 1) AS percent_positive
FROM review_sentiment s
JOIN reviews r ON r.review_id = s.review_id
JOIN universities u ON u.university_id = r.university_id
GROUP BY u.university_id, u.name, u.state
HAVING COUNT(*) >= 30
ORDER BY percent_positive DESC, reviews DESC
LIMIT 10;

-- name: Bottom 10 universities by share of positive reviews (at least 30 reviews)
SELECT u.name, u.state, COUNT(*) AS reviews,
       ROUND(100 * AVG(s.label = 'positive'), 1) AS percent_positive
FROM review_sentiment s
JOIN reviews r ON r.review_id = s.review_id
JOIN universities u ON u.university_id = r.university_id
GROUP BY u.university_id, u.name, u.state
HAVING COUNT(*) >= 30
ORDER BY percent_positive ASC, reviews DESC
LIMIT 10;
