"""Tests the loader's data preparation with a fake MySQL connection (no server needed)."""
from unittest.mock import MagicMock

import pandas as pd

from src.clean_data import clean
from src.load_to_mysql import load_reviews, load_universities, run_schema
from tests.make_fake_sample import make_fake_raw


def make_clean_df(tmp_path):
    """Clean fake data, save it as CSV and read it back like load_to_mysql.main() does."""
    path = tmp_path / "clean.csv"
    clean(make_fake_raw(n_universities=10)).to_csv(path, index=False)
    df = pd.read_csv(path, parse_dates=["review_date"])
    df["review_date"] = df["review_date"].dt.date
    return df


def test_load_reviews_builds_valid_rows(tmp_path):
    df = make_clean_df(tmp_path)
    conn = MagicMock()
    cur = conn.cursor.return_value

    # pretend MySQL answers "SELECT COUNT(*)" with the number of reviews
    cur.fetchone.return_value = (len(df),)

    assert load_universities(conn, df) == len(df)   # (fake answer, just checks it runs)
    n = load_reviews(conn, df)

    assert n == len(df)
    # every row must have 9 values (7 review fields + university name + state)
    # and no NaN/NA leaking into MySQL
    review_batches = [c for c in cur.executemany.call_args_list
                      if "INSERT INTO reviews" in c.args[0]]
    assert review_batches
    for call in review_batches:
        for row in call.args[1]:
            assert len(row) == 9
            assert not any(isinstance(v, float) and v != v for v in row)
            assert not any(v is pd.NA or v is pd.NaT for v in row)


def test_names_are_matched_by_mysql_not_python():
    """Regression test: 'DeVry' and 'Devry' must not crash the loader."""
    df = pd.DataFrame({
        "university": ["DeVry University", "Devry University"],
        "state": ["CA", "CA"],
        "department": ["Math", "Math"], "professor": ["A", "B"],
        "rating": [4.0, 5.0], "difficulty": [3.0, 2.0],
        "review_date": [pd.NaT, pd.NaT], "review_text": ["Good teacher.", "Fun class."],
    })
    conn = MagicMock()
    conn.cursor.return_value.fetchone.return_value = (2,)
    assert load_reviews(conn, df) == 2


def test_schema_runs_every_statement():
    conn = MagicMock()
    run_schema(conn)
    executed = [c.args[0] for c in conn.cursor.return_value.execute.call_args_list]
    assert len(executed) == 4                     # 4 CREATE TABLE statements
    assert all("CREATE TABLE" in s for s in executed)
