"""Builds a fake raw DataFrame shaped like the Mendeley RateMyProfessor sample.

Used only for testing the pipeline when the real file is not available.
The column names below are the ones the Mendeley page documents; the real
CSV may spell them slightly differently (the cleaner tolerates that).
"""
import numpy as np
import pandas as pd


def make_fake_raw(n_universities: int = 150, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    # uneven review counts: some universities big, some small
    counts = (rng.pareto(1.2, n_universities) * 150 + 20).astype(int)

    rows = []
    for i, n in enumerate(counts):
        for j in range(n):
            rows.append((
                f"University {i:03d}", f"Dept {j % 7}", "CA", f"Prof {j % 40}",
                rng.integers(1, 6), rng.integers(1, 6), rng.integers(1, 6),
                rng.integers(1, 6), f"20{rng.integers(10, 24)}-0{rng.integers(1, 9)}-1{rng.integers(0, 9)}",
                f"This is review number {j} about teaching and homework, variant {rng.integers(0, 10**6)}.",
            ))
    df = pd.DataFrame(rows, columns=[
        "School name", "Department name", "State name", "Professor name",
        "Star rating", "Student star", "Difficulty index", "Student difficult",
        "Post date", "Comment",
    ])

    # sprinkle in the kinds of mess the cleaner must handle
    df.loc[df.sample(200, random_state=1).index, "Comment"] = "ok"          # too short
    df.loc[df.sample(100, random_state=2).index, "Comment"] = None          # missing
    df.loc[df.sample(100, random_state=3).index, "Student star"] = 99       # invalid rating
    df.loc[df.sample(100, random_state=4).index, "Post date"] = "not a date"
    df.loc[df.sample(50, random_state=5).index, "Comment"] = "  spaced   out   review text here  "
    df = pd.concat([df, df.head(300)], ignore_index=True)                   # exact duplicates
    return df
