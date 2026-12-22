"""Tests for removing "No Comments" reviews, with a fake MySQL connection."""
from unittest.mock import MagicMock

import pytest

from src import remove_placeholders as rp


def fake_connection():
    conn = MagicMock()
    conn.cursor.return_value.fetchall.return_value = [
        (1, "Great teacher."), (2, "No Comments"), (3, "no comments."), (4, "No comments, avoid!")]
    return conn


def test_finds_only_placeholders():
    assert rp.find_placeholder_ids(fake_connection()) == [2, 3]


def test_nothing_is_deleted_without_apply(monkeypatch):
    conn = fake_connection()
    monkeypatch.setattr(rp, "get_connection", lambda: conn)
    rp.main([])
    conn.cursor.return_value.executemany.assert_not_called()
    conn.commit.assert_not_called()


def test_a_failure_undoes_everything():
    conn = fake_connection()
    conn.cursor.return_value.execute.side_effect = RuntimeError
    with pytest.raises(RuntimeError):
        rp.remove(conn, [2, 3])
    conn.rollback.assert_called_once()
    conn.commit.assert_not_called()
