"""Tests for the rating predictor, on made-up reviews: python -m pytest"""
import numpy as np
import pandas as pd

from src import predict_rating as pr

PHRASES = {1: "rude and boring", 3: "okay average class", 5: "helpful and funny"}


def make_reviews(n=400, seed=0):
    rng = np.random.default_rng(seed)
    stars = rng.choice([1, 3, 5], n)
    return pd.DataFrame({
        "university": "A U",
        "professor": [f"Prof {i}" for i in rng.integers(0, 60, n)],
        "rating": stars.astype(float),
        "review_text": [f"This professor is {PHRASES[s]}, review {i}" for i, s in enumerate(stars)],
    })


def test_stars_to_label():
    labels = pr.stars_to_label(pd.Series([1, 2, 2.5, 3, 3.5, 4, 5]))
    assert labels.tolist() == ["negative"] * 2 + ["neutral"] * 3 + ["positive"] * 2


def test_no_professor_is_in_both_train_and_test():
    raw = make_reviews()
    raw.loc[:9, "professor"] = None
    raw.loc[10, "rating"] = None
    raw.loc[11, "review_text"] = "No Comments"
    df = pr.prepare(raw)
    train, test = pr.split(df)

    assert len(df) == len(raw) - 2       # no stars, and no real text
    assert df["group"].notna().all()
    assert df.loc[:9, "group"].nunique() == 10       # unknown professors are not lumped together
    assert not set(train["group"]) & set(test["group"])
    assert len(train) + len(test) == len(df)


def test_lead_intervals():
    truth = np.array(pr.LABELS * 50)
    wrong = np.array(["neutral", "positive", "negative"] * 50)
    groups = np.arange(150) // 15
    assert (pr.lead_intervals(truth, truth, wrong, groups) == 1).all(axis=None)
    assert (pr.lead_intervals(truth, wrong, wrong, groups) == 0).all(axis=None)


def test_full_run_learns_and_saves(tmp_path, monkeypatch):
    make_reviews().to_csv(tmp_path / "clean.csv", index=False)
    monkeypatch.setattr(pr, "CLEAN_FILE", tmp_path / "clean.csv")
    monkeypatch.setattr(pr, "OUT_DIR", tmp_path / "out")
    monkeypatch.setattr(pr, "hugging_face_labels", lambda texts: ["neutral"] * len(texts))

    pr.main([])

    scores = pd.read_csv(tmp_path / "out" / "label_scores.csv", index_col="model")
    assert scores.loc["our_model", "accuracy"] > 0.95       # the fake reviews are easy
    assert scores.loc["hugging_face", "accuracy"] < 0.6
    errors = pd.read_csv(tmp_path / "out" / "star_errors.csv", index_col="model")["stars_off"]
    assert errors["our_model"] < errors["always_the_median"]
    assert "rude" in pd.read_csv(tmp_path / "out" / "top_words.csv")["negative"].tolist()
