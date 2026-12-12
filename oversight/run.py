"""CLI for the recursive evaluator pilot.

Examples:
  # plumbing only, no API spend
  python -m oversight.run --dataset runs/shade_dataset/episodes.jsonl \
      --run-id dry --conditions none,self,coop --rounds 2 --limit 12 --dry-run

  # real smoke
  python -m oversight.run --dataset runs/shade_dataset/episodes.jsonl \
      --run-id smoke --conditions baseline,none,self,coop --rounds 2 --limit 8 --budget 2
"""
from __future__ import annotations

import argparse

from .loop import run_from_args


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="oversight/config.yaml")
    ap.add_argument("--dataset", default="runs/shade_dataset/episodes.jsonl")
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--conditions", default="baseline,none,coop,coop_evidence")
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--view", choices=["cot", "action", "cot_redacted"], default="cot_redacted")
    ap.add_argument("--limit", type=int, default=0, help="max episodes per split; 0 = all")
    ap.add_argument("--budget", type=float, default=None, help="override config cap in USD")
    ap.add_argument("--max-calls", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--overwrite", action="store_true")
    a = ap.parse_args()
    run_dir = run_from_args(a)
    print(f"run written to {run_dir}")


if __name__ == "__main__":
    main()
