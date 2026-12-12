"""Recompute metrics and summary.md from an existing run, with no API calls.

Example:
  python -m oversight.analyze runs/oversight/smoke_real2
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .loop import _metrics_for, _read_jsonl, _summary_md, _write_metrics_csv


def analyze(run_dir: str | Path) -> list[dict]:
    run_dir = Path(run_dir)
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    records = _read_jsonl(run_dir / "records.jsonl")
    keys = sorted({(r["condition"], int(r["round"]), r["split"]) for r in records if r.get("kind") == "eval"})
    rows = []
    for condition, round_no, split in keys:
        m = _metrics_for(records, condition, round_no, split)
        if m:
            rows.append(m)
    _write_metrics_csv(run_dir / "metrics.csv", rows)
    (run_dir / "metrics.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    (run_dir / "summary.md").write_text(_summary_md(rows, manifest), encoding="utf-8")
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    a = ap.parse_args()
    rows = analyze(a.run_dir)
    print(f"{len(rows)} metric rows written to {a.run_dir}")


if __name__ == "__main__":
    main()
