"""Day 4: run the questions in sql/analysis.sql, print each answer as a table,
and save every answer as a CSV file in reports/analysis/ (used for charts on Day 5).

Usage:
    python -m src.run_analysis
"""
import re

import pandas as pd

from src.config import REPORTS_DIR
from src.load_to_mysql import get_connection
from src.run_sanity_checks import read_queries

OUT_DIR = REPORTS_DIR / "analysis"


def file_name(title: str) -> str:
    """'01 Sentiment by year' -> '01_sentiment_by_year.csv'"""
    slug = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")
    return f"{slug}.csv"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 200)
    pd.set_option("display.max_colwidth", 80)

    conn = get_connection()
    cur = conn.cursor()
    for title, query in read_queries("analysis.sql"):
        cur.execute(query)
        columns = [c[0] for c in cur.description]
        result = pd.DataFrame(cur.fetchall(), columns=columns)

        print(f"\n== {title} ==")
        print(result.to_string(index=False))
        result.to_csv(OUT_DIR / file_name(title), index=False)
    conn.close()

    print(f"\nAll answers saved as CSV files in {OUT_DIR}")


if __name__ == "__main__":
    main()
