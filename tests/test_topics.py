"""Tests for topic scoring using a fake model and a fake MySQL (no downloads)."""
from unittest.mock import MagicMock

import sqlglot

from src.run_sanity_checks import read_queries
from src.run_topics import CHUNK_SIZE, TOPICS, run, tag


def fake_classifier(texts, candidate_labels, hypothesis_template, multi_label, truncation):
    """Pretends to be the zero-shot pipeline. Texts containing 'hard' score high on difficulty."""
    out = []
    for t in texts:
        scores = {phrase: 0.1 for phrase in candidate_labels}
        if "hard" in t:
            scores[TOPICS["difficulty"]] = 0.95
            scores[TOPICS["workload"]] = 0.6
        ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
        out.append({"sequence": t, "labels": [k for k, _ in ranked],
                    "scores": [v for _, v in ranked]})
    return out


def test_tag_returns_all_topics_best_first():
    [topics] = tag(["very hard class"], fake_classifier)
    assert len(topics) == len(TOPICS)                      # every topic gets a score
    assert topics[:2] == [("difficulty", 0.95), ("workload", 0.6)]
    assert [s for _, s in topics] == sorted((s for _, s in topics), reverse=True)


def test_run_saves_all_scores_in_chunks():
    n = CHUNK_SIZE + 5
    conn = MagicMock()
    cur = conn.cursor.return_value
    cur.fetchall.return_value = [(i, f"review {i} is hard") for i in range(1, n + 1)]

    assert run(conn, fake_classifier) == n

    saved = [c.args[1] for c in cur.executemany.call_args_list]
    assert len(saved) == 2
    rows = [row for batch in saved for row in batch]
    assert len(rows) == n * len(TOPICS)                    # 7 rows per review
    assert all(len(row) == 3 for row in rows)              # id, topic, score
    assert {row[1] for row in rows} == set(TOPICS)         # only known topics
    assert sorted({row[0] for row in rows}) == list(range(1, n + 1))


def test_topic_sql_file_parses_as_mysql():
    queries = read_queries("topic_checks.sql")
    assert len(queries) == 5
    for _, q in queries:
        sqlglot.parse_one(q, read="mysql")


def test_analysis_sql_file_parses_as_mysql():
    queries = read_queries("analysis.sql")
    assert len(queries) == 11
    for _, q in queries:
        sqlglot.parse_one(q, read="mysql")
