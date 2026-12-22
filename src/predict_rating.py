"""Can review text predict the star rating, and does our own model beat Hugging Face?

Usage:
    python -m src.clean_data        # first, if data/processed is empty
    python -m src.predict_rating    # add --skip-hf to leave out the Hugging Face model

Two questions, answered on the same held-out reviews:
  1. negative / neutral / positive: our model vs the Hugging Face model
  2. the star rating itself (1-5): how many stars is our model off by?

All reviews of one professor are kept on the same side of the split. Otherwise
the model could recognise a professor's name instead of reading the review.
Results are saved in reports/rating/.
"""
import argparse
import sys

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error
from sklearn.model_selection import GridSearchCV, GroupKFold, StratifiedGroupKFold
from sklearn.pipeline import Pipeline

from src.config import CLEAN_FILE, RANDOM_SEED, REPORTS_DIR

OUT_DIR = REPORTS_DIR / "rating"
LABELS = ["negative", "neutral", "positive"]
PLACEHOLDER = "no comments"     # the site shows this when a student wrote nothing
N_BOOTSTRAP = 1000


def stars_to_label(stars: pd.Series) -> pd.Series:
    """Below 2.5 stars = negative, 2.5 to 3.5 = neutral, above 3.5 = positive."""
    label = np.select([stars < 2.5, stars > 3.5], ["negative", "positive"], "neutral")
    return pd.Series(label, index=stars.index)


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    """Reviews with a rating and real text, plus the label and the professor group."""
    df = df.dropna(subset=["rating", "review_text"])
    empty = df["review_text"].str.lower().str.strip(" .!") == PLACEHOLDER
    print(f"Left out {empty.sum():,} reviews that only say 'No Comments'")
    df = df[~empty].reset_index(drop=True)
    df["label"] = stars_to_label(df["rating"])
    # an unknown professor gets a group of their own
    own_name = pd.Series([f"unknown {i}" for i in df.index], index=df.index)
    professor = df["professor"].astype("object").fillna(own_name)
    df["group"] = df["university"].astype(str) + " | " + professor.astype(str)
    return df


def split(df: pd.DataFrame):
    """80% train, 20% test, with no professor in both."""
    folds = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)
    train, test = next(folds.split(df, df["label"], df["group"]))
    return df.iloc[train], df.iloc[test]


def text_model(model) -> Pipeline:
    """Count words and word pairs (TF-IDF), then a simple linear model."""
    return Pipeline([
        ("words", TfidfVectorizer(ngram_range=(1, 2), min_df=3, sublinear_tf=True)),
        ("model", model),
    ])


def train_classifier(train: pd.DataFrame) -> Pipeline:
    """Settings are chosen by cross-validation inside the training data only."""
    search = GridSearchCV(
        text_model(LogisticRegression(max_iter=2000)),
        {"model__C": [0.3, 1, 3, 10], "model__class_weight": [None, "balanced"]},
        scoring="f1_macro", cv=GroupKFold(5), n_jobs=-1,
    )
    search.fit(train["review_text"], train["label"], groups=train["group"])
    print(f"Best settings: {search.best_params_}")
    return search.best_estimator_


def train_star_model(train: pd.DataFrame) -> Pipeline:
    search = GridSearchCV(
        text_model(Ridge()), {"model__alpha": [0.3, 1, 3, 10]},
        scoring="neg_mean_absolute_error", cv=GroupKFold(5), n_jobs=-1,
    )
    search.fit(train["review_text"], train["rating"], groups=train["group"])
    return search.best_estimator_


def score_labels(truth, predictions: dict) -> pd.DataFrame:
    """Accuracy, and macro F1 (every class counts equally, so neutral matters too)."""
    rows = {}
    for name, predicted in predictions.items():
        per_class = f1_score(truth, predicted, labels=LABELS, average=None, zero_division=0)
        rows[name] = {"accuracy": accuracy_score(truth, predicted), "macro_f1": per_class.mean(),
                      **{f"f1_{label}": f for label, f in zip(LABELS, per_class)}}
    return pd.DataFrame(rows).T.rename_axis("model")


def lead_intervals(truth, ours, theirs, groups) -> pd.DataFrame:
    """95% range for our lead in accuracy and macro F1, resampling whole professors.

    If a range includes 0, that lead may just be noise.
    """
    group_ids, _ = pd.factorize(np.asarray(groups))
    n_groups = group_ids.max() + 1

    def tables(predicted):
        """One truth x prediction count table per professor."""
        out = np.zeros((n_groups, len(LABELS), len(LABELS)))
        rows = pd.Categorical(truth, LABELS).codes
        np.add.at(out, (group_ids, rows, pd.Categorical(predicted, LABELS).codes), 1)
        return out

    def scores(table):
        right = np.diag(table)
        f1 = 2 * right / np.maximum(table.sum(axis=0) + table.sum(axis=1), 1)
        return np.array([right.sum() / table.sum(), f1.mean()])

    our_tables, their_tables = tables(ours), tables(theirs)
    rng = np.random.default_rng(RANDOM_SEED)
    leads = []
    for _ in range(N_BOOTSTRAP):
        sample = rng.integers(0, n_groups, n_groups)
        leads.append(scores(our_tables[sample].sum(axis=0))
                     - scores(their_tables[sample].sum(axis=0)))
    low, high = np.percentile(leads, [2.5, 97.5], axis=0)
    return pd.DataFrame({"low": low, "high": high},
                        index=pd.Index(["accuracy", "macro_f1"], name="our_lead_in"))


def top_words(model: Pipeline, n: int = 15) -> pd.DataFrame:
    """The words that push the model most towards each label."""
    words = model["words"].get_feature_names_out()
    weights = model["model"].coef_
    return pd.DataFrame({label: words[np.argsort(row)[::-1][:n]]
                         for label, row in zip(model["model"].classes_, weights)})


def hugging_face_labels(texts) -> list:
    """Same model as Day 2, run only on the held-out reviews."""
    from src.run_sentiment import classify, load_classifier
    # similar lengths together = less padding = faster; then back to the original order
    texts = pd.Series(list(texts))
    order = texts.str.len().sort_values(kind="stable").index
    labels = [label for label, _ in classify(texts[order], load_classifier())]
    return pd.Series(labels, index=order).sort_index().tolist()


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-hf", action="store_true", help="skip the Hugging Face model")
    args = parser.parse_args(argv)

    if not CLEAN_FILE.exists():
        sys.exit(f"Missing {CLEAN_FILE}. Run: python -m src.clean_data")
    train, test = split(prepare(pd.read_csv(CLEAN_FILE)))
    print(f"{len(train):,} reviews to learn from, {len(test):,} held out for the test")

    X, X_test = train["review_text"], test["review_text"]
    classifier = train_classifier(train)
    predictions = {
        "always_most_common": DummyClassifier().fit(X, train["label"]).predict(X_test),
        "our_model": classifier.predict(X_test),
    }
    if not args.skip_hf:
        predictions["hugging_face"] = hugging_face_labels(X_test)

    scores = score_labels(test["label"], predictions)
    print("\nNegative / neutral / positive:")
    print(scores.round(3).to_string())
    if "hugging_face" in predictions:
        leads = lead_intervals(test["label"], predictions["our_model"],
                               predictions["hugging_face"], test["group"])
        print("\nOur lead over Hugging Face (95% range):")
        print(leads.round(3).to_string())

    average = DummyRegressor(strategy="median").fit(X, train["rating"]).predict(X_test)
    stars = train_star_model(train).predict(X_test).clip(1, 5)
    errors = pd.Series({"always_the_median": mean_absolute_error(test["rating"], average),
                        "our_model": mean_absolute_error(test["rating"], stars)},
                       name="stars_off").rename_axis("model")
    print("\nStar rating, average number of stars off:")
    print(errors.round(3).to_string())

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    scores.to_csv(OUT_DIR / "label_scores.csv")
    if "hugging_face" in predictions:
        leads.to_csv(OUT_DIR / "lead_over_hugging_face.csv")
    errors.to_csv(OUT_DIR / "star_errors.csv")
    top_words(classifier).to_csv(OUT_DIR / "top_words.csv", index=False)
    test.assign(predicted_stars=stars, **predictions).to_csv(
        OUT_DIR / "test_predictions.csv", index=False)
    print(f"\nSaved results to {OUT_DIR}")


if __name__ == "__main__":
    main()
