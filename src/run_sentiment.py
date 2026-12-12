"""Day 2: label every review as negative / neutral / positive with a Hugging Face
model and save the result in the review_sentiment table.

Usage:
    python -m src.run_sentiment --limit 200   # quick test on 200 reviews
    python -m src.run_sentiment               # all reviews (safe to stop and re-run:
                                              # reviews that already have a label are skipped)

The first run downloads the model (about 500 MB) once; later runs reuse it.
"""
import argparse
import time

from src.load_to_mysql import get_connection

# A RoBERTa model trained on lots of short texts. It gives exactly the three
# labels our table allows: negative, neutral, positive.
MODEL_NAME = "cardiffnlp/twitter-roberta-base-sentiment-latest"
ALLOWED_LABELS = {"negative", "neutral", "positive"}

CHUNK_SIZE = 500    # reviews per save to MySQL (progress is kept after each chunk)
BATCH_SIZE = 32     # reviews the model reads at once


def load_classifier():
    """Load the Hugging Face model. Uses the graphics card if there is one."""
    # imported here so the rest of the file (and the tests) work without torch
    import torch
    from transformers import pipeline

    return pipeline(
        "text-classification",
        model=MODEL_NAME,
        device=0 if torch.cuda.is_available() else -1,   # -1 = normal processor
        truncation=True,        # cut reviews that are too long for the model
        max_length=512,
        batch_size=BATCH_SIZE,
    )


def classify(texts, classifier):
    """Return a list of (label, score) for each text, in the same order."""
    results = classifier(list(texts))
    out = []
    for r in results:
        label = r["label"].lower()
        if label not in ALLOWED_LABELS:
            raise ValueError(f"Unexpected label from model: {r['label']!r}")
        out.append((label, round(float(r["score"]), 4)))
    return out


def fetch_unlabelled(conn, limit=None):
    """Reviews that do not have a sentiment yet, as [(review_id, text), ...]."""
    sql = (
        "SELECT r.review_id, r.review_text FROM reviews r "
        "LEFT JOIN review_sentiment s ON s.review_id = r.review_id "
        "WHERE s.review_id IS NULL ORDER BY r.review_id"
    )
    params = ()
    if limit:
        sql += " LIMIT %s"
        params = (limit,)
    cur = conn.cursor()
    cur.execute(sql, params)
    return cur.fetchall()


def save_chunk(conn, rows, labels):
    """Save one chunk of results (INSERT IGNORE = never creates duplicates)."""
    data = [(review_id, label, score, MODEL_NAME)
            for (review_id, _), (label, score) in zip(rows, labels)]
    cur = conn.cursor()
    cur.executemany(
        "INSERT IGNORE INTO review_sentiment (review_id, label, score, model_name) "
        "VALUES (%s, %s, %s, %s)",
        data,
    )
    conn.commit()


def run(conn, classifier, limit=None) -> int:
    """Label all reviews that still need it. Returns how many were labelled."""
    todo = fetch_unlabelled(conn, limit)
    total = len(todo)
    print(f"{total:,} reviews to label.")
    start = time.time()

    for i in range(0, total, CHUNK_SIZE):
        chunk = todo[i:i + CHUNK_SIZE]
        # sorting by length makes batches of similar size, which is faster
        chunk.sort(key=lambda row: len(row[1]))
        labels = classify([text for _, text in chunk], classifier)
        save_chunk(conn, chunk, labels)

        done = min(i + CHUNK_SIZE, total)
        speed = done / max(time.time() - start, 0.001)
        minutes_left = (total - done) / speed / 60
        print(f"  {done:,} / {total:,} done  (about {minutes_left:.0f} min left)")
    return total


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, help="only label this many reviews (for a test)")
    args = parser.parse_args()

    conn = get_connection()
    print(f"Loading model {MODEL_NAME} (the first time this downloads about 500 MB)...")
    classifier = load_classifier()
    run(conn, classifier, args.limit)
    conn.close()
    print("Done. Next: python -m src.run_sanity_checks sentiment_checks.sql")


if __name__ == "__main__":
    main()
