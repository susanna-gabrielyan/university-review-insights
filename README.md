# University Review Insights

A data science portfolio project: about 20,000 student reviews are cleaned, stored in MySQL, labelled with **sentiment** and **topics** by Hugging Face models, and analysed with SQL.

**Stack:** Python, pandas, MySQL 8, Hugging Face Transformers

> **Important:** the source reviews are about **professors**, not about universities as a whole. Each review is linked to the university where that professor teaches, and all "university" results in this project are **aggregates of professor reviews per university**.

## Status

| Day | Goal | Status |
|-----|------|--------|
| 1 | Data + database (download, inspect, clean, MySQL schema and load) | done |
| 2 | Sentiment analysis (Hugging Face) into `review_sentiment` | done |
| 3 | Topic scoring (zero-shot) into `review_topics` | done |
| 4 | SQL analysis: questions answered with queries | todo |
| 5 | Polish: README, charts, tests | todo |

## Key results so far

Data: 19,774 cleaned reviews from 555 universities (2000–2018).

- **Sentiment:** 59% positive, 29% negative, 11% neutral. The labels agree with the students' own star ratings: positive reviews average 4.50 stars, neutral 3.32, negative 1.97.
- **What reviews talk about** (topic score ≥ 0.7): teaching quality 66%, grading and exams 46%, helpfulness 43%, workload 27%, difficulty 23%, personality 18%, course content 11%.
- **What students complain about:** reviews about difficulty (40% negative), workload (38%) and personality (37%) are the most negative. Reviews that mention helpfulness are almost never negative (2.7%).

## Dataset and attribution

This project uses a sample of:

> **Big Data Set from RateMyProfessor.com for Professors' Teaching Evaluation**, Mendeley Data, Version 2.
> https://data.mendeley.com/datasets/fvtfjyvw7d/2
> Authors and DOI: *copy them from the "Cite this dataset" box on the Mendeley page.*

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
src/            Python scripts (inspect, clean, load, sentiment, topics, checks)
sql/            schema.sql and the check queries for each day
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

python -m pytest              # optional: tests
```

Both model scripts accept `--limit 200` for a quick test, and skip reviews that are already done, so they can be stopped with Ctrl+C and continued later.

## Cleaning rules

- Trim and collapse whitespace; drop reviews with no text or fewer than 10 characters.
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
