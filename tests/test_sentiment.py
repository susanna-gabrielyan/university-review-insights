"""Tests for the sentiment script using a fake model and a fake MySQL (no downloads)."""
from unittest.mock import MagicMock

import pytest
import sqlglot

from src.run_sanity_checks import read_queries
from src.run_sentiment import CHUNK_SIZE, classify, run


def fake_classifier(texts):
    """Pretends to be the Hugging Face pipeline: 'love' -> positive, else negative."""
    return [{"label": "Positive" if "love" in t else "negative", "score": 0.987654}
            for t in texts]


def test_classify_lowercases_labels_and_rounds_scores():
    out = classify(["I love it", "awful"], fake_classifier)
    assert out == [("positive", 0.9877), ("negative", 0.9877)]


def test_classify_rejects_unknown_label():
    bad = lambda texts: [{"label": "LABEL_7", "score": 0.5} for _ in texts]
    with pytest.raises(ValueError):
        classify(["x"], bad)


def test_run_saves_every_review_in_chunks():
    n = CHUNK_SIZE + 10                      # forces two chunks
    conn = MagicMock()
    cur = conn.cursor.return_value
    cur.fetchall.return_value = [(i, f"review {i} love") for i in range(1, n + 1)]

    assert run(conn, fake_classifier) == n

    saved = [c.args[1] for c in cur.executemany.call_args_list]
    assert [len(s) for s in saved] == [CHUNK_SIZE, 10]
    ids = sorted(row[0] for batch in saved for row in batch)
    assert ids == list(range(1, n + 1))          # nobody skipped or duplicated
    assert all(len(row) == 4 for batch in saved for row in batch)


def test_sentiment_sql_file_parses_as_mysql():
    queries = read_queries("sentiment_checks.sql")
    assert len(queries) == 5
    for _, q in queries:
        sqlglot.parse_one(q, read="mysql")
