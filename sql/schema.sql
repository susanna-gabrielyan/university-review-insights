-- Schema for University Review Insights (MySQL 8, InnoDB, utf8mb4).
-- src/load_to_mysql.py creates the database named in .env and runs this file.
-- By hand:  mysql -u root -p university_reviews < sql/schema.sql
-- Note: reviews are about PROFESSORS; each review is linked to the university
-- the professor teaches at, so "university" results are aggregates of those reviews.

-- One row per university (name + state is unique, because some names repeat across states)
CREATE TABLE IF NOT EXISTS universities (
    university_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    name          VARCHAR(200) NOT NULL,
    state         VARCHAR(50)  NOT NULL DEFAULT '',
    PRIMARY KEY (university_id),
    UNIQUE KEY uq_university_name_state (name, state)
) ENGINE=InnoDB;

-- One row per review (the cleaned CSV)
CREATE TABLE IF NOT EXISTS reviews (
    review_id      INT UNSIGNED NOT NULL AUTO_INCREMENT,
    university_id  INT UNSIGNED NOT NULL,
    professor_name VARCHAR(150) NULL,
    department     VARCHAR(150) NULL,
    rating         DECIMAL(2,1) NULL,          -- student's own star rating, 1-5
    difficulty     DECIMAL(2,1) NULL,          -- student's difficulty score, 1-5
    review_date    DATE         NULL,
    review_text    TEXT         NOT NULL,
    text_length    SMALLINT UNSIGNED NOT NULL, -- characters, handy for filtering
    PRIMARY KEY (review_id),
    CONSTRAINT fk_reviews_university
        FOREIGN KEY (university_id) REFERENCES universities (university_id)
        ON DELETE CASCADE,
    -- "reviews per university" and "university over time" queries
    KEY idx_reviews_university_date (university_id, review_date),
    KEY idx_reviews_date (review_date),
    KEY idx_reviews_rating (rating),
    -- keyword search in SQL, e.g. MATCH(review_text) AGAINST ('parking')
    FULLTEXT KEY ft_reviews_text (review_text)
) ENGINE=InnoDB;

-- Day 2: one sentiment result per review (filled by the Hugging Face model)
CREATE TABLE IF NOT EXISTS review_sentiment (
    review_id  INT UNSIGNED NOT NULL,
    label      ENUM('negative', 'neutral', 'positive') NOT NULL,
    score      DECIMAL(5,4) NOT NULL,          -- model confidence, 0-1
    model_name VARCHAR(100) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (review_id),
    KEY idx_sentiment_label (label),
    CONSTRAINT fk_sentiment_review
        FOREIGN KEY (review_id) REFERENCES reviews (review_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- Day 3: topic tags, many per review (e.g. 'teaching', 'workload', 'grading')
CREATE TABLE IF NOT EXISTS review_topics (
    review_id  INT UNSIGNED NOT NULL,
    topic      VARCHAR(50)  NOT NULL,
    score      DECIMAL(5,4) NULL,              -- confidence, if the tagger gives one
    PRIMARY KEY (review_id, topic),
    KEY idx_topics_topic (topic),
    CONSTRAINT fk_topics_review
        FOREIGN KEY (review_id) REFERENCES reviews (review_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;
