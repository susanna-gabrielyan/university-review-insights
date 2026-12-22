"""Shared settings for the project: paths, sampling limits and column names."""
from pathlib import Path

# --- Paths -----------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
SQL_DIR = ROOT / "sql"
REPORTS_DIR = ROOT / "reports"

# The Mendeley sample file you download by hand (see README).
RAW_FILE = RAW_DIR / "RateMyProfessor_Sample data.csv"
CLEAN_FILE = PROCESSED_DIR / "reviews_clean.csv"

# --- Sampling limits (decided on Day 1) ------------------------------------
MAX_REVIEWS = 50_000          # hard cap on the final dataset
TOP_UNIVERSITIES = 100        # keep the N universities with the most reviews
PER_UNIVERSITY_CAP = 500      # at most this many reviews per university
MIN_TEXT_CHARS = 10           # drop very short comments ("ok", "good")
PLACEHOLDER_TEXT = "no comments"   # shown by the site when a student wrote nothing
RANDOM_SEED = 42              # makes the sample reproducible

# --- Column names -----------------------------------------------------------
# We don't know the exact header spelling in the Mendeley CSV, so each of our
# standard names lists the spellings we accept (compared after lowercasing and
# removing spaces/punctuation). The first match in each list wins.
# If inspect_data.py shows a column we missed, just add its name here.
COLUMN_ALIASES = {
    "university":   ["schoolname", "school", "universityname", "university"],
    "department":   ["departmentname", "department"],
    "state":        ["statename", "state"],
    "professor":    ["professorname", "professor"],
    # "Student star" is the rating this one student gave; "Star rating" is the
    # professor's overall average. We prefer the per-review one.
    "rating":       ["studentstar", "starrating", "rating"],
    "difficulty":   ["studentdifficult", "studentdifficulty", "difficultyindex", "difficulty"],
    "review_date":  ["postdate", "date"],
    "review_text":  ["comment", "comments", "reviewtext", "review", "text"],
}
REQUIRED_COLUMNS = ["university", "review_text"]
