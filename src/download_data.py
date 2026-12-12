"""Step 3a: make sure the raw RateMyProfessor sample is in data/raw/.

Source: "Big Data Set from RateMyProfessor.com for Professors' Teaching
Evaluation", Mendeley Data, CC BY 4.0
https://data.mendeley.com/datasets/fvtfjyvw7d/2

Mendeley asks for a browser download, so there are two ways to use this script:
  1. Download "RateMyProfessor_Sample data.csv" by hand and drop it in data/raw/
     (then just run this script to confirm it is found).
  2. If you have a direct file link, pass it:  python -m src.download_data --url <link>
"""
import argparse
import shutil
import urllib.request

from src.config import RAW_DIR, RAW_FILE

DATASET_PAGE = "https://data.mendeley.com/datasets/fvtfjyvw7d/2"


def download(url: str) -> None:
    """Stream a file from `url` into data/raw/ (no loading into memory)."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {url} ...")
    with urllib.request.urlopen(url) as response, open(RAW_FILE, "wb") as out:
        shutil.copyfileobj(response, out)
    print(f"Saved to {RAW_FILE}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="direct link to the sample CSV")
    args = parser.parse_args()

    if args.url:
        download(args.url)

    if RAW_FILE.exists():
        size_mb = RAW_FILE.stat().st_size / 1_000_000
        print(f"Found {RAW_FILE.name} ({size_mb:.1f} MB). Next: python -m src.inspect_data")
    else:
        print(f"Missing: {RAW_FILE}")
        print(f"Download the sample CSV from {DATASET_PAGE}")
        print(f"and save it as: {RAW_FILE}")


if __name__ == "__main__":
    main()
