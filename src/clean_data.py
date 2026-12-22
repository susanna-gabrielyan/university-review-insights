"""Step 4: clean the raw CSV and save a balanced sample to data/processed/.

What it does, in order:
  1. rename columns to our standard names
  2. tidy text (strip, collapse whitespace) and drop empty, very short
     and "No Comments" reviews
  3. convert ratings to numbers (1-5) and dates to real dates
  4. drop duplicate reviews
  5. keep the top N universities by review count, at most K reviews each,
     and never more than MAX_REVIEWS in total (if the data is already smaller
     than MAX_REVIEWS, everything is kept)
"""
import sys

import pandas as pd

from src.config import (
    CLEAN_FILE, COLUMN_ALIASES, MAX_REVIEWS, MIN_TEXT_CHARS, PER_UNIVERSITY_CAP,
    PLACEHOLDER_TEXT, PROCESSED_DIR, RANDOM_SEED, RAW_FILE, REQUIRED_COLUMNS, TOP_UNIVERSITIES,
)
from src.inspect_data import find_columns

# Final column order of the cleaned file
OUTPUT_COLUMNS = [
    "university", "state", "department", "professor",
    "rating", "difficulty", "review_date", "review_text",
]


def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Keep only the columns we need, under our own names."""
    found = find_columns(df)
    missing = [c for c in REQUIRED_COLUMNS if c not in found]
    if missing:
        sys.exit(
            f"Could not find columns for {missing}.\n"
            f"Columns in the file: {list(df.columns)}\n"
            f"Add the right spelling to COLUMN_ALIASES in src/config.py."
        )
    out = pd.DataFrame({standard: df[real] for standard, real in found.items()})
    for col in OUTPUT_COLUMNS:          # optional columns that were not found
        if col not in out:
            out[col] = pd.NA
    return out[OUTPUT_COLUMNS]


def is_placeholder(texts: pd.Series) -> pd.Series:
    """True where the review only says "No Comments" (any case, with or without . or !)."""
    return texts.str.lower().str.strip(" .!") == PLACEHOLDER_TEXT


def clean_text_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Strip spaces, collapse repeated whitespace, drop unusable rows."""
    for col in ["university", "state", "department", "professor", "review_text"]:
        df[col] = (
            df[col].astype("string")
            .str.replace(r"\s+", " ", regex=True)
            .str.replace("\\'", "'", regex=False)   # "King\'s" -> "King's" (source quirk)
            .str.strip()
        )
        df[col] = df[col].replace("", pd.NA)

    df = df.dropna(subset=["university", "review_text"])
    df = df[df["review_text"].str.len() >= MIN_TEXT_CHARS]
    df = df[~is_placeholder(df["review_text"])]
    return df


def clean_numbers_and_dates(df: pd.DataFrame) -> pd.DataFrame:
    """Ratings -> numbers in 1..5 (anything else becomes missing); dates -> dates."""
    for col in ["rating", "difficulty"]:
        values = pd.to_numeric(df[col], errors="coerce")
        df[col] = values.where(values.between(1, 5))
    # errors="coerce" turns unparseable dates into NaT instead of crashing
    df["review_date"] = pd.to_datetime(df["review_date"], errors="coerce").dt.date
    return df


def sample_universities(df: pd.DataFrame) -> pd.DataFrame:
    """Balanced sample: top universities by review count, capped per university."""
    if len(df) <= MAX_REVIEWS:
        print(f"Only {len(df):,} rows after cleaning (<= {MAX_REVIEWS:,}); keeping all.")
        return df

    counts = df["university"].value_counts()
    top = counts.head(TOP_UNIVERSITIES).index
    df = df[df["university"].isin(top)]

    # shuffle once, then take the first PER_UNIVERSITY_CAP rows of each university
    # (= a random sample of up to that many reviews per university)
    df = df.sample(frac=1, random_state=RANDOM_SEED)
    df = df.groupby("university").head(PER_UNIVERSITY_CAP)
    if len(df) > MAX_REVIEWS:           # safety net for unusual settings
        df = df.sample(MAX_REVIEWS, random_state=RANDOM_SEED)
    return df


def clean(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Full cleaning pipeline on an already-loaded DataFrame (also used in tests)."""
    df = standardize_columns(df_raw)
    n_start = len(df)

    df = clean_text_columns(df)
    df = clean_numbers_and_dates(df)

    before = len(df)
    df = df.drop_duplicates(subset=["university", "professor", "review_date", "review_text"])
    print(f"Rows: {n_start:,} raw -> {before:,} after text cleaning "
          f"-> {len(df):,} after removing {before - len(df):,} duplicates")

    df = sample_universities(df)
    df = df.sort_values(["university", "review_date"]).reset_index(drop=True)
    return df


def main() -> None:
    if not RAW_FILE.exists():
        sys.exit(f"Missing {RAW_FILE}. Run: python -m src.download_data")

    df = clean(pd.read_csv(RAW_FILE, low_memory=False))

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN_FILE, index=False)
    print(f"\nSaved {len(df):,} reviews from {df['university'].nunique():,} universities "
          f"to {CLEAN_FILE}")
    print(df["university"].value_counts().describe().round(1).to_string())


if __name__ == "__main__":
    main()
