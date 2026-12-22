# University Review Insights

A data science portfolio project: about 19,000 student reviews are cleaned, stored in MySQL, labelled with **sentiment** and **topics** by Hugging Face models, and analysed with SQL.

**Stack:** Python, pandas, MySQL 8, Hugging Face Transformers

> **Important:** the source reviews are about **professors**, not about universities as a whole. Each review is linked to the university where that professor teaches, and all "university" results in this project are **aggregates of professor reviews per university**.

## Status

| Day | Goal | Status |
|-----|------|--------|
| 1 | Data + database (download, inspect, clean, MySQL schema and load) | done |
| 2 | Sentiment analysis (Hugging Face) into `review_sentiment` | done |
| 3 | Topic scoring (zero-shot) into `review_topics` | done |
| 4 | SQL analysis: 11 questions answered with queries (`sql/analysis.sql`) | done |
| 5 | Charts and write-up | done |
| 6 | Own model: predict the star rating from the text, compared with Hugging Face | done |

## Key findings

Data: 18,820 cleaned reviews from 554 universities (2000–2018). Sentiment: 62% positive, 31% negative, 7% neutral.

**1. Harder courses get far fewer positive reviews.** This is the strongest pattern in the data: 80% of reviews are positive when students rate a course easy (difficulty 1), but only 21% when they rate it hardest (difficulty 5). Average stars fall from 4.31 to 2.15.

![Harder courses get far fewer positive reviews](images/difficulty_vs_sentiment.png)

**2. Helpfulness is what students praise; difficulty and workload are what they complain about.** Helpfulness comes up in 68% of positive reviews but only 4% of negative ones.

![Topics in negative vs positive reviews](images/topics_negative_vs_positive.png)

**3. Single words carry a lot of signal.** Reviews that say "funny" are 86% positive; "boring" 35%; "rude" 8%.

![Share of positive reviews by word](images/words_vs_sentiment.png)

**4. Sentiment barely changed over the years.** From 2003 to 2018, 58–66% of reviews each year were positive and 28–33% negative. The average star rating stayed between 3.5 and 3.8.

> **A correction:** an earlier version of this project said that reviews became more opinionated over time. That was a data problem. When a student wrote nothing, the site shows "No Comments", and those 954 empty reviews were counted as real ones. They were 28% of the reviews in 2002 and 21% in 2003, but almost none after 2008, which looked like a fading neutral share. Once they were removed, the trend disappeared.

![Sentiment by year](images/sentiment_by_year.png)

**More results** (all in `sql/analysis.sql`):
- **The model is checked against the stars:** positive reviews average 4.50 stars, neutral 3.35, negative 1.97. Only 1.3% of reviews have 4.5 or 5 stars but negative text, and reading them ("Man this guy is BORING…") shows the text is negative, so the star rating is the odd one out, not the model.
- **Departments:** Literature, Music and Physical Education get the most positive reviews; Nursing, Economics, Physics and Computer Science the least (departments with 100+ reviews).
- **Negative reviews are slightly longer** (227 characters on average, against 209 for neutral and 205 for positive).

To reproduce: `python -m src.run_analysis` (saves every answer as CSV in `reports/analysis/`), then `python -m src.make_charts` (saves the charts in `images/`).

## Can review text predict the star rating?

Yes, fairly well. A simple model trained on 15,057 of these reviews (TF-IDF word counts and logistic regression) was compared with the Hugging Face sentiment model on 3,762 reviews neither had seen. Stars were grouped as negative (below 2.5), neutral (2.5 to 3.5) and positive (above 3.5).

| Model | Accuracy | Macro F1 | F1 negative | F1 neutral | F1 positive |
|-------|----------|----------|-------------|------------|-------------|
| Always "positive" | 59.6% | 0.25 | 0.00 | 0.00 | 0.75 |
| Own model | 75.1% | **0.69** | 0.77 | **0.44** | 0.85 |
| Hugging Face | **77.9%** | 0.63 | 0.77 | 0.22 | **0.89** |

- **Neither model wins outright.** Hugging Face gets more reviews right overall (1 to 4 points more). The own model is better when all three classes count equally (macro F1, 0.04 to 0.08 higher). Both gaps are larger than chance would explain (95% ranges).
- **The difference is the neutral reviews.** The own model finds 49% of them, Hugging Face only 15%. The price is that it also calls more positive reviews neutral.
- **Predicting the exact stars:** a similar model (ridge regression) is off by 0.69 stars on average, against 1.20 when always guessing the median.
- **Words that point to each group:** "worst", "horrible" and "avoid" (negative); "but", "sometimes" and "not bad" (neutral); "great", "awesome" and "amazing" (positive).

How the comparison was kept fair: no professor appears in both the training and the test reviews, and settings were chosen using the training reviews only. The own model did have one advantage: it learned from this site's star ratings, while Hugging Face was trained on tweets and never saw a star. Reviews that only say "No Comments" were already removed during cleaning.

To reproduce: `python -m src.predict_rating` (about 3 minutes on a 4-core CPU; no MySQL needed).

## Dataset and attribution

This project uses a sample of:

> **Big Data Set from RateMyProfessor.com for Professors' Teaching Evaluation**, Mendeley Data, Version 2.
> https://data.mendeley.com/datasets/fvtfjyvw7d/2
> Citation: He, Jibo (2020), "Big Data Set from RateMyProfessor.com for Professors' Teaching Evaluation", Mendeley Data, V2, doi: 10.17632/fvtfjyvw7d.2

Licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/).
Changes made: only the `RateMyProfessor_Sample data.csv` file (20,000 rows) is used; text and values were cleaned and invalid ratings, very short reviews and duplicates were removed. The original data is not endorsed by or affiliated with this project.

The code in this repository is separate from the dataset; the dataset keeps its own license. The data files are not included in the repository.

## Models

| Task | Model | Notes |
|------|-------|-------|
| Sentiment | [`cardiffnlp/twitter-roberta-base-sentiment-latest`](https://huggingface.co/cardiffnlp/twitter-roberta-base-sentiment-latest) | negative / neutral / positive with a confidence score |
| Topics | [`MoritzLaurer/deberta-v3-xsmall-zeroshot-v1.1-all-33`](https://huggingface.co/MoritzLaurer/deberta-v3-xsmall-zeroshot-v1.1-all-33) | zero-shot, multi-label; a 0–1 score for each of 7 topics is saved, and SQL decides the cutoff |

Topics: teaching quality, workload, grading and exams, difficulty, helpfulness, personality, course content.

## Project structure

```
src/            Python scripts (inspect, clean, load, sentiment, topics, analysis, charts)
sql/            schema.sql, check queries, and analysis.sql (the 11 questions)
images/         charts used in this README
data/raw/       the downloaded CSV (not committed)
data/processed/ the cleaned CSV (not committed)
notebooks/      exploration notebooks
tests/          pytest tests (fake data and fake models, no MySQL or downloads needed)
```

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # then put your MySQL password in .env

# 1. Download "RateMyProfessor_Sample data.csv" from the Mendeley page above
#    and save it in data/raw/ (Mendeley needs a browser download).
python -m src.download_data   # checks the file is in place
python -m src.inspect_data    # shape, missing values, duplicates, text lengths
python -m src.clean_data      # -> data/processed/reviews_clean.csv
python -m src.load_to_mysql   # creates the database and loads the data (--reset to reload)
python -m src.run_sanity_checks

# 2. Models (the first run downloads each model once)
python -m src.run_sentiment   # ~10 min on a laptop CPU
python -m src.run_sanity_checks sentiment_checks.sql
python -m src.run_topics      # slow: ~5 hours on a laptop CPU; safe to stop and re-run
python -m src.run_sanity_checks topic_checks.sql

# 3. Analysis and charts
python -m src.run_analysis
python -m src.make_charts

# 4. Predict the star rating from the text (needs only the cleaned CSV)
python -m src.predict_rating

python -m pytest              # optional: tests
```

Both model scripts accept `--limit 200` for a quick test, and skip reviews that are already done, so they can be stopped with Ctrl+C and continued later.

## Cleaning rules

- Trim and collapse whitespace; drop reviews with no text, fewer than 10 characters, or only "No Comments" (what the site shows when a student wrote nothing).
- Ratings and difficulty must be 1–5, otherwise they become missing. The per-review "Student star" is preferred over the professor's overall "Star rating".
- Dates that cannot be parsed become missing; duplicates are removed.
- If more than 50,000 reviews remain, keep the 100 universities with the most reviews, at most 500 each. The sample used here is smaller, so everything was kept.
- All limits live in `src/config.py`.

## Database schema

| Table | Purpose |
|-------|---------|
| `universities` | one row per university (name + state is unique) |
| `reviews` | one row per review, foreign key to `universities` |
| `review_sentiment` | one sentiment label and score per review |
| `review_topics` | one score per review and topic (7 rows per review) |

Indexes cover the common questions: reviews per university, university over time, rating filters, and a full-text index on the review text. See `sql/schema.sql`.

## Limitations

- Reviews come from RateMyProfessors, a self-selected sample of students; they describe individual professors and may not represent a whole university.
- Most universities have few reviews (median about 20), so university comparisons only include universities with at least 30 reviews, and small differences should not be over-read.
- The topic model is small and fast but imperfect: it tends to over-tag "grading and exams", and very short reviews ("Good professor") often get no strong topic.
- Reviews are anonymous and may be biased toward very positive or very negative experiences.
