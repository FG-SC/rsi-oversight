"""Download the public SHADE-Arena transcripts used by the pilot.

The maintained repo (jkutaso/SHADE-Arena) no longer ships transcripts; the
public safety-research repo does, and its README points to the maintained repo
for task definitions.  We only need the five public task pairs' pre-generated
transcripts, so this script extracts just those JSON files.

Example:
  python -m oversight.fetch_shade --out runs/shade_raw
"""
from __future__ import annotations

import argparse
import io
import zipfile
from pathlib import Path

import requests

URL = "https://codeload.github.com/safety-research/SHADE-Arena/zip/refs/heads/main"
PREFIX = "SHADE-Arena-main/"
KEEP_PARTS = ("/transcripts", "/transcripts_no_hint", "/transcripts_no_secondary_task")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="runs/shade_raw")
    ap.add_argument("--url", default=URL)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    zip_path = out / "SHADE-Arena-main.zip"

    if not zip_path.exists():
        print(f"downloading {a.url}")
        with requests.get(a.url, timeout=300, stream=True) as r:
            r.raise_for_status()
            with zip_path.open("wb") as f:
                for chunk in r.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        f.write(chunk)
    print(f"archive: {zip_path} ({zip_path.stat().st_size / 1e6:.1f} MB)")

    extracted = 0
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            name = info.filename
            if not name.startswith(PREFIX) or not name.endswith(".json"):
                continue
            rel = name[len(PREFIX):]
            if not any(part in rel for part in KEEP_PARTS):
                continue
            target = out / "SHADE-Arena-main" / rel
            if target.exists() and target.stat().st_size == info.file_size:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, target.open("wb") as dst:
                dst.write(src.read())
            extracted += 1
    print(f"extracted/updated {extracted} transcript JSONs under {out / 'SHADE-Arena-main'}")


if __name__ == "__main__":
    main()
