"""Run a SQL checks file and print each result as a small table.

    python -m src.run_sanity_checks                       # sql/sanity_checks.sql (Day 1)
    python -m src.run_sanity_checks sentiment_checks.sql  # any other file in sql/
"""
import sys

import pandas as pd

from src.config import SQL_DIR
from src.load_to_mysql import get_connection


def read_queries(filename: str = "sanity_checks.sql") -> list:
    """Split a checks file into (title, query) pairs using the '-- name:' markers."""
    queries, title, buffer = [], None, []
    for line in (SQL_DIR / filename).read_text(encoding="utf-8").splitlines():
        if line.startswith("-- name:"):
            title = line.removeprefix("-- name:").strip()
            buffer = []
        elif line.strip().startswith("--") or not line.strip():
            continue
        else:
            buffer.append(line)
            if line.rstrip().endswith(";") and title:
                queries.append((title, "\n".join(buffer).rstrip(";")))
                title, buffer = None, []
    return queries


def main() -> None:
    filename = sys.argv[1] if len(sys.argv) > 1 else "sanity_checks.sql"
    conn = get_connection()
    cur = conn.cursor()
    for title, query in read_queries(filename):
        cur.execute(query)
        columns = [c[0] for c in cur.description]
        print(f"\n== {title} ==")
        print(pd.DataFrame(cur.fetchall(), columns=columns).to_string(index=False))
    conn.close()


if __name__ == "__main__":
    main()
