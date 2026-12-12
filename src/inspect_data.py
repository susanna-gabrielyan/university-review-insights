"""Step 3b: look at the raw CSV before touching it.

Prints shape, columns, missing values, duplicates and the length distribution
of the review text, and saves the same report to reports/inspection_report.txt.
"""
import sys

import pandas as pd

from src.config import COLUMN_ALIASES, RAW_FILE, REPORTS_DIR


def normalize(name: str) -> str:
    """'Student star' -> 'studentstar' so spellings can be compared."""
    return "".join(ch for ch in str(name).lower() if ch.isalnum())


def find_columns(df: pd.DataFrame) -> dict:
    """Map our standard names (university, review_text, ...) to real columns."""
    lookup = {normalize(c): c for c in df.columns}
    found = {}
    for standard, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in lookup:
                found[standard] = lookup[alias]
                break
    return found


def build_report(df: pd.DataFrame) -> str:
    lines = []
    add = lines.append

    add(f"Shape: {df.shape[0]:,} rows x {df.shape[1]} columns\n")
    add("Columns and types:")
    add(df.dtypes.to_string())

    add("\nMissing values (count and %):")
    missing = df.isna().sum()
    pct = (missing / len(df) * 100).round(2)
    add(pd.DataFrame({"missing": missing, "percent": pct}).to_string())

    add(f"\nFully duplicated rows: {df.duplicated().sum():,}")

    cols = find_columns(df)
    add("\nColumns matched to our standard names:")
    for standard in COLUMN_ALIASES:
        add(f"  {standard:12s} -> {cols.get(standard, '(not found)')}")

    if "review_text" in cols:
        lengths = df[cols["review_text"]].dropna().astype(str).str.len()
        add("\nReview text length (characters):")
        add(lengths.describe(percentiles=[0.05, 0.25, 0.5, 0.75, 0.95, 0.99]).round(1).to_string())
        add(f"  shorter than 10 chars: {(lengths < 10).sum():,}")

    if "university" in cols:
        counts = df[cols["university"]].value_counts()
        add(f"\nDistinct universities: {len(counts):,}")
        add("Top 10 by review count:")
        add(counts.head(10).to_string())

    for standard in ("rating", "difficulty"):
        if standard in cols:
            add(f"\n{standard} ({cols[standard]}) value counts:")
            add(df[cols[standard]].value_counts(dropna=False).sort_index().head(15).to_string())

    return "\n".join(lines)


def main() -> None:
    if not RAW_FILE.exists():
        sys.exit(f"Missing {RAW_FILE}. Run: python -m src.download_data")

    # low_memory=False avoids mixed-type warnings on big CSVs
    df = pd.read_csv(RAW_FILE, low_memory=False)
    report = build_report(df)
    print(report)

    REPORTS_DIR.mkdir(exist_ok=True)
    (REPORTS_DIR / "inspection_report.txt").write_text(report, encoding="utf-8")
    print(f"\nSaved to {REPORTS_DIR / 'inspection_report.txt'}")


if __name__ == "__main__":
    main()
