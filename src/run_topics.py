"""Day 3: score every review on 7 topics and save the scores in review_topics.

How it works ("zero-shot classification"): the model is never trained on our topics.
For each review and each topic it answers "how true is the sentence
'This example is about <topic>.'?" and gives a score from 0 to 1.
One review can be about several topics (multi-label).

We save ALL 7 scores for every review. Later, SQL decides what counts as a tag
(for example score >= 0.5), so the cutoff can be changed without re-running the model.

Usage:
    python -m src.run_topics --limit 200           # quick test, also prints examples
    python -m src.run_topics --limit 200 --redo    # delete old topic rows, test again
    python -m src.run_topics                       # all reviews (safe to stop and re-run)
"""
import argparse
import time

from src.load_to_mysql import get_connection

# A small, fast zero-shot model (142 MB, MIT license).
MODEL_NAME = "MoritzLaurer/deberta-v3-xsmall-zeroshot-v1.1-all-33"
HYPOTHESIS_TEMPLATE = "This example is about {}."   # style recommended on the model's page

# topic name in the database -> short phrase shown to the model
TOPICS = {
    "teaching_quality": "teaching quality",
    "workload":         "homework and workload",
    "grading_exams":    "grading and exams",
    "difficulty":       "course difficulty",
    "helpfulness":      "helpfulness",
    "personality":      "the professor's personality",
    "course_content":   "course content",
}
PHRASE_TO_TOPIC = {phrase: topic for topic, phrase in TOPICS.items()}

CHUNK_SIZE = 200          # reviews per save to MySQL
BATCH_SIZE = 16           # texts the model reads at once


def load_classifier():
    """Load the zero-shot model. Uses the graphics card if there is one."""
    import torch
    from transformers import pipeline

    return pipeline(
        "zero-shot-classification",
        model=MODEL_NAME,
        device=0 if torch.cuda.is_available() else -1,
        batch_size=BATCH_SIZE,
    )


def tag(texts, classifier):
    """For each text return all topics as a list of (topic, score), best first."""
    results = classifier(
        list(texts),
        candidate_labels=list(TOPICS.values()),
        hypothesis_template=HYPOTHESIS_TEMPLATE,
        multi_label=True,           # topics are independent: a review can be about several
        truncation=True,
    )
    if isinstance(results, dict):   # the pipeline returns a single dict for a single text
        results = [results]

    tagged = []
    for r in results:
        pairs = [(PHRASE_TO_TOPIC[label], round(float(score), 4))
                 for label, score in zip(r["labels"], r["scores"])]
        pairs.sort(key=lambda p: p[1], reverse=True)
        tagged.append(pairs)
    return tagged


def fetch_untagged(conn, limit=None):
    """Reviews that have no topic scores yet, as [(review_id, text), ...]."""
    sql = (
        "SELECT r.review_id, r.review_text FROM reviews r "
        "LEFT JOIN review_topics t ON t.review_id = r.review_id "
        "WHERE t.review_id IS NULL GROUP BY r.review_id, r.review_text "
        "ORDER BY r.review_id"
    )
    params = ()
    if limit:
        sql += " LIMIT %s"
        params = (limit,)
    cur = conn.cursor()
    cur.execute(sql, params)
    return cur.fetchall()


def save_chunk(conn, rows, tagged):
    """Save one chunk (INSERT IGNORE = never creates duplicates)."""
    data = [(review_id, topic, score)
            for (review_id, _), topics in zip(rows, tagged)
            for topic, score in topics]
    cur = conn.cursor()
    cur.executemany(
        "INSERT IGNORE INTO review_topics (review_id, topic, score) VALUES (%s, %s, %s)",
        data,
    )
    conn.commit()


def run(conn, classifier, limit=None) -> int:
    """Score all reviews that still need it. Returns how many reviews were scored."""
    todo = fetch_untagged(conn, limit)
    total = len(todo)
    print(f"{total:,} reviews to score.")
    start = time.time()

    for i in range(0, total, CHUNK_SIZE):
        chunk = todo[i:i + CHUNK_SIZE]
        chunk.sort(key=lambda row: len(row[1]))      # similar lengths = faster batches
        save_chunk(conn, chunk, tag([text for _, text in chunk], classifier))

        done = min(i + CHUNK_SIZE, total)
        seconds = time.time() - start
        speed = done / max(seconds, 0.001)
        print(f"  {done:,} / {total:,} done  ({speed:.1f} reviews/sec, "
              f"about {(total - done) / speed / 60:.1f} min left)")
    return total


def show_examples(conn, n=6):
    """Print a few scored reviews so you can judge the quality by eye."""
    cur = conn.cursor()
    cur.execute(
        "SELECT r.review_text, "
        "GROUP_CONCAT(CONCAT(t.topic, ' ', ROUND(t.score, 2)) ORDER BY t.score DESC SEPARATOR ', ') "
        "FROM review_topics t JOIN reviews r ON r.review_id = t.review_id "
        "WHERE CHAR_LENGTH(r.review_text) > 100 "
        "GROUP BY r.review_id, r.review_text ORDER BY r.review_id LIMIT %s",
        (n,),
    )
    print("\nExamples (all 7 topic scores, best first):")
    for text, topics in cur.fetchall():
        print(f"\n  \"{text[:150]}\"\n    -> {topics}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, help="only score this many reviews (for a test)")
    parser.add_argument("--redo", action="store_true",
                        help="delete all existing topic scores first")
    args = parser.parse_args()

    conn = get_connection()
    if args.redo:
        conn.cursor().execute("DELETE FROM review_topics")
        conn.commit()
        print("Old topic scores deleted.")

    print(f"Loading model {MODEL_NAME} ...")
    classifier = load_classifier()
    run(conn, classifier, args.limit)
    if args.limit:
        show_examples(conn)
    conn.close()
    print("\nDone. Next: python -m src.run_sanity_checks topic_checks.sql")


if __name__ == "__main__":
    main()
