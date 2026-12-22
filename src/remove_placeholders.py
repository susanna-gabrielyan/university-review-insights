"""Remove "No Comments" reviews from a database that was loaded before the cleaning
step dropped them. All other reviews keep their sentiment and topic results, so the
slow model steps do not have to be repeated.

Usage:
    python -m src.remove_placeholders           # only shows what would be removed
    python -m src.remove_placeholders --apply   # removes them
"""
import argparse

import pandas as pd

from src.clean_data import is_placeholder
from src.load_to_mysql import get_connection


def find_placeholder_ids(conn) -> list:
    """Ids of the reviews to remove, using the same rule as the cleaning step."""
    cur = conn.cursor()
    cur.execute("SELECT review_id, review_text FROM reviews ORDER BY review_id")
    df = pd.DataFrame(cur.fetchall(), columns=["review_id", "review_text"])
    return df.loc[is_placeholder(df["review_text"]), "review_id"].tolist()


def remove(conn, review_ids: list) -> int:
    """Delete the reviews, then universities without any review left.

    MySQL deletes the matching sentiment and topic rows itself (ON DELETE CASCADE).
    Everything is saved in one go: if a step fails, nothing is removed.
    Returns how many universities were removed.
    """
    cur = conn.cursor()
    try:
        cur.executemany("DELETE FROM reviews WHERE review_id = %s", [(i,) for i in review_ids])
        cur.execute(
            "DELETE u FROM universities u "
            "LEFT JOIN reviews r ON r.university_id = u.university_id "
            "WHERE r.review_id IS NULL"
        )
        removed_universities = cur.rowcount
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return removed_universities


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="really remove the reviews")
    args = parser.parse_args(argv)

    conn = get_connection()
    ids = find_placeholder_ids(conn)
    print(f"Found {len(ids):,} reviews that only say 'No Comments'.")
    if not ids:
        print("Nothing to do.")
    elif not args.apply:
        print("Nothing was changed. To remove them: python -m src.remove_placeholders --apply")
    else:
        n_unis = remove(conn, ids)
        print(f"Removed them, and {n_unis:,} universities that had no other reviews.")
        print("Next: python -m src.run_analysis, then python -m src.make_charts")
    conn.close()


if __name__ == "__main__":
    main()
