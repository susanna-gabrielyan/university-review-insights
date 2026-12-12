"""Step 6: create the MySQL database/tables and load the cleaned reviews.

Usage:
    python -m src.load_to_mysql            # load (refuses if reviews already exist)
    python -m src.load_to_mysql --reset    # drop all tables first, then load

Credentials come from .env (copy .env.example to .env and edit it).
"""
import argparse
import os
import sys

import mysql.connector
import pandas as pd
from dotenv import load_dotenv

from src.config import CLEAN_FILE, ROOT, SQL_DIR

BATCH_SIZE = 1000   # rows per INSERT batch

# Children first, so foreign keys don't block the drops
TABLES_TO_DROP = ["review_topics", "review_sentiment", "reviews", "universities"]


def get_connection(with_database: bool = True):
    """Open a MySQL connection using the values from .env."""
    load_dotenv(ROOT / ".env")
    config = {
        "host": os.getenv("MYSQL_HOST", "localhost"),
        "port": int(os.getenv("MYSQL_PORT", "3306")),
        "user": os.getenv("MYSQL_USER", "root"),
        "password": os.getenv("MYSQL_PASSWORD", ""),
    }
    if with_database:
        config["database"] = os.getenv("MYSQL_DATABASE", "university_reviews")
    return mysql.connector.connect(**config)


def create_database() -> None:
    """CREATE DATABASE IF NOT EXISTS, using the name from .env."""
    db_name = os.getenv("MYSQL_DATABASE", "university_reviews")
    conn = get_connection(with_database=False)
    cur = conn.cursor()
    # backticks protect the name; utf8mb4 supports all characters and emoji
    cur.execute(
        f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
        "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
    )
    conn.close()


def run_schema(conn) -> None:
    """Run every statement in sql/schema.sql (statements are separated by ';')."""
    script = (SQL_DIR / "schema.sql").read_text(encoding="utf-8")
    # remove '--' comment lines first so the split on ';' is safe
    lines = [ln for ln in script.splitlines() if not ln.strip().startswith("--")]
    cur = conn.cursor()
    for statement in "\n".join(lines).split(";"):
        if statement.strip():
            cur.execute(statement)
    conn.commit()


def none_if_missing(value):
    """MySQL wants None, not NaN/NA/NaT, for NULL."""
    return None if pd.isna(value) else value


def load_universities(conn, df: pd.DataFrame) -> int:
    """Insert each distinct (name, state) once; return how many universities exist.

    MySQL treats names that differ only in upper/lower case or accents (for
    example 'DeVry University' and 'Devry University') as the SAME university,
    and INSERT IGNORE quietly skips the duplicate. That is what we want.
    """
    unis = df[["university", "state"]].copy()
    unis["state"] = unis["state"].fillna("")
    unis = unis.drop_duplicates()

    cur = conn.cursor()
    cur.executemany(
        "INSERT IGNORE INTO universities (name, state) VALUES (%s, %s)",
        list(unis.itertuples(index=False, name=None)),
    )
    conn.commit()

    cur.execute("SELECT COUNT(*) FROM universities")
    return cur.fetchone()[0]


def load_reviews(conn, df: pd.DataFrame) -> int:
    """Insert all reviews. Returns how many reviews are in the table afterwards.

    The university_id is looked up by MySQL itself (the SELECT below), so the
    name matching always follows the same rules as the universities table.
    (Matching names in Python caused a KeyError for 'DeVry' vs 'Devry'.)
    """
    sql = (
        "INSERT INTO reviews (university_id, professor_name, department, rating, "
        "difficulty, review_date, review_text, text_length) "
        "SELECT university_id, %s, %s, %s, %s, %s, %s, %s "
        "FROM universities WHERE name = %s AND state = %s"
    )
    rows = []
    for r in df.itertuples(index=False):
        rows.append((
            none_if_missing(r.professor),
            none_if_missing(r.department),
            none_if_missing(r.rating),
            none_if_missing(r.difficulty),
            none_if_missing(r.review_date),
            r.review_text,
            len(r.review_text),
            r.university,                               # used by the WHERE part
            "" if pd.isna(r.state) else r.state,
        ))

    cur = conn.cursor()
    for start in range(0, len(rows), BATCH_SIZE):
        cur.executemany(sql, rows[start:start + BATCH_SIZE])
        conn.commit()
        print(f"  ... {min(start + BATCH_SIZE, len(rows)):,} / {len(rows):,} reviews")

    cur.execute("SELECT COUNT(*) FROM reviews")
    return cur.fetchone()[0]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reset", action="store_true", help="drop all tables before loading")
    args = parser.parse_args()

    if not CLEAN_FILE.exists():
        sys.exit(f"Missing {CLEAN_FILE}. Run: python -m src.clean_data")

    df = pd.read_csv(CLEAN_FILE, parse_dates=["review_date"])
    df["review_date"] = df["review_date"].dt.date          # DATE, not DATETIME

    create_database()
    conn = get_connection()

    if args.reset:
        cur = conn.cursor()
        for table in TABLES_TO_DROP:
            cur.execute(f"DROP TABLE IF EXISTS {table}")
        conn.commit()

    run_schema(conn)

    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM reviews")
    if cur.fetchone()[0] > 0:
        sys.exit("The reviews table already has data. Re-run with --reset to reload.")

    n_unis = load_universities(conn, df)
    n = load_reviews(conn, df)
    print(f"Loaded {n_unis:,} universities and {n:,} reviews.")
    if n != len(df):
        print(f"WARNING: the file has {len(df):,} reviews but MySQL has {n:,}.")
    print("Next: python -m src.run_sanity_checks")
    conn.close()


if __name__ == "__main__":
    main()
