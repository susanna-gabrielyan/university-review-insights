"""Day 5: turn the Day 4 answers (reports/analysis/*.csv) into PNG charts in images/.

Usage:
    python -m src.run_analysis   # first, if reports/analysis is empty
    python -m src.make_charts

The images/ folder is committed to GitHub so the README can show the charts.
"""
import matplotlib

matplotlib.use("Agg")                      # draw to files, no window needed
import matplotlib.pyplot as plt
import pandas as pd

from src.config import REPORTS_DIR, ROOT

IN_DIR = REPORTS_DIR / "analysis"
OUT_DIR = ROOT / "images"

# Colors: one blue for "positive", one orange for "negative", quiet greys for text and grid.
POSITIVE = "#257de0"
NEGATIVE = "#f47230"
TEXT = "#191919"
MUTED = "#666666"
GRID = "#e6e6e6"


def style(ax, title, subtitle):
    """Shared look: title + subtitle, light grid, no box around the plot."""
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold", color=TEXT, pad=26)
    ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=9.5, color=MUTED)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9.5, length=0)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT_DIR / name, dpi=160, facecolor="white")
    plt.close(fig)
    print(f"  saved images/{name}")


def chart_difficulty():
    df = pd.read_csv(IN_DIR / "02_do_harder_courses_get_worse_reviews.csv")
    fig, ax = plt.subplots(figsize=(7, 4))
    labels = [f"{int(d)}" for d in df["difficulty"]]
    bars = ax.bar(labels, df["pct_positive"], color=POSITIVE, width=0.55)
    ax.bar_label(bars, labels=[f"{v:.0f}%" for v in df["pct_positive"]],
                 padding=3, fontsize=9.5, color=TEXT)
    ax.set_xlabel("Difficulty the student gave the course (1 = easy, 5 = hard)",
                  color=MUTED, fontsize=9.5)
    ax.set_ylim(0, 100)
    ax.set_yticks([])
    style(ax, "Harder courses get far fewer positive reviews",
          "Share of reviews the sentiment model labels positive")
    save(fig, "difficulty_vs_sentiment.png")


def chart_topics():
    df = pd.read_csv(IN_DIR / "03_topics_in_negative_vs_positive_reviews.csv")
    df = df.sort_values("difference")                  # most "negative" topics at the top
    names = df["topic"].map({
        "teaching_quality": "Teaching quality", "workload": "Workload",
        "grading_exams": "Grading and exams", "difficulty": "Difficulty",
        "helpfulness": "Helpfulness", "personality": "Personality",
        "course_content": "Course content"}).fillna(df["topic"])
    y = range(len(df))
    h = 0.38
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    ax.barh([i + h / 2 for i in y], df["pct_of_negative_reviews"], height=h,
            color=NEGATIVE, label="Negative reviews")
    ax.barh([i - h / 2 for i in y], df["pct_of_positive_reviews"], height=h,
            color=POSITIVE, label="Positive reviews")
    ax.set_yticks(list(y), names, color=TEXT)
    ax.set_xlim(0, 100)
    ax.xaxis.grid(True, color=GRID)
    ax.set_xlabel("% of reviews that mention the topic (topic score ≥ 0.7)",
                  color=MUTED, fontsize=9.5)
    ax.legend(frameon=False, fontsize=9.5, loc="lower right")
    style(ax, "What students talk about in negative vs positive reviews",
          "Difficulty and workload lean negative; helpfulness is almost only praised")
    save(fig, "topics_negative_vs_positive.png")


def chart_words():
    df = pd.read_csv(IN_DIR / "11_what_happens_when_students_use_these_words.csv")
    df = df.sort_values("pct_positive")
    fig, ax = plt.subplots(figsize=(7, 4.4))
    labels = [f'"{w}"' for w in df["word"]]
    bars = ax.barh(labels, df["pct_positive"], color=POSITIVE, height=0.55)
    ax.bar_label(bars, labels=[f"{v:.0f}%  ({n:,} reviews)"
                               for v, n in zip(df["pct_positive"], df["reviews"])],
                 padding=4, fontsize=9, color=MUTED)
    ax.set_xlim(0, 125)
    ax.set_xticks([])
    ax.tick_params(axis="y", colors=TEXT)
    style(ax, "One word says a lot",
          "Share of positive reviews among reviews that contain each word")
    save(fig, "words_vs_sentiment.png")


def chart_years():
    df = pd.read_csv(IN_DIR / "01_sentiment_by_year.csv")
    fig, ax = plt.subplots(figsize=(7.5, 4))
    ax.plot(df["review_year"], df["pct_positive"], color=POSITIVE, linewidth=2)
    ax.plot(df["review_year"], df["pct_negative"], color=NEGATIVE, linewidth=2)
    last = df.iloc[-1]
    ax.text(last["review_year"] + 0.3, last["pct_positive"], "Positive",
            color=TEXT, fontsize=9.5, va="center")
    ax.text(last["review_year"] + 0.3, last["pct_negative"], "Negative",
            color=TEXT, fontsize=9.5, va="center")
    ax.set_ylim(0, 80)
    ax.set_xticks(range(int(df["review_year"].min()), int(df["review_year"].max()) + 1, 2))
    ax.set_xlim(df["review_year"].min() - 0.5, df["review_year"].max() + 2.5)
    ax.yaxis.grid(True, color=GRID)
    ax.set_ylabel("% of reviews", color=MUTED, fontsize=9.5)
    style(ax, "Reviews became more opinionated over time",
          "Neutral reviews faded: both positive and negative shares grew (years with 100+ reviews)")
    save(fig, "sentiment_by_year.png")


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    chart_difficulty()
    chart_topics()
    chart_words()
    chart_years()
    print("Done. The charts are in the images folder.")


if __name__ == "__main__":
    main()
