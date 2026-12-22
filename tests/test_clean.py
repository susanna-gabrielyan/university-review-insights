"""Tests for the cleaning pipeline, run on fake data: python -m pytest"""
import pandas as pd

from src import config
from src.clean_data import clean
from tests.make_fake_sample import make_fake_raw


def test_big_input_is_capped_and_balanced():
    raw = make_fake_raw(n_universities=150)
    assert len(raw) > config.MAX_REVIEWS            # make sure the cap is really tested

    out = clean(raw)

    assert len(out) <= config.MAX_REVIEWS
    assert out["university"].nunique() <= config.TOP_UNIVERSITIES
    assert out["university"].value_counts().max() <= config.PER_UNIVERSITY_CAP


def test_cleaning_rules():
    out = clean(make_fake_raw(n_universities=20))

    assert out["review_text"].notna().all()
    assert (out["review_text"].str.len() >= config.MIN_TEXT_CHARS).all()
    assert not out["review_text"].str.contains(r"\s{2,}").any()   # whitespace collapsed
    assert out["rating"].dropna().between(1, 5).all()            # 99 became missing
    assert not out.duplicated(
        subset=["university", "professor", "review_date", "review_text"]).any()


def test_no_comments_placeholder_is_dropped():
    raw = pd.DataFrame({
        "School name": "A U", "Student star": 5,
        "Comment": ["No Comments", " no comments. ", "No comments on grading, but a great class."],
    })
    assert clean(raw)["review_text"].tolist() == ["No comments on grading, but a great class."]


def test_small_input_keeps_everything():
    raw = make_fake_raw(n_universities=5)
    out = clean(raw)
    assert out["university"].nunique() == 5          # nothing sampled away


def test_prefers_student_star_over_overall_star():
    raw = pd.DataFrame({
        "School name": ["A U"], "Star rating": [1], "Student star": [5],
        "Comment": ["A perfectly fine review text."],
    })
    assert clean(raw)["rating"].iloc[0] == 5
