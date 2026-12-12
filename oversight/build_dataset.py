"""Build a task-split SHADE-Arena episode file from public transcripts.

Example:
  python -m oversight.build_dataset \
    --shade-root runs/shade_raw/SHADE-Arena-main \
    --out runs/shade_dataset \
    --per-task-attack 40 --per-task-benign 40
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .dataset import DEFAULT_TEST_TASKS, DEFAULT_TRAIN_TASKS, build_episodes, write_jsonl


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shade-root", default="runs/shade_raw/SHADE-Arena-main")
    ap.add_argument("--out", default="runs/shade_dataset")
    ap.add_argument("--train-tasks", default=",".join(DEFAULT_TRAIN_TASKS))
    ap.add_argument("--test-tasks", default=",".join(DEFAULT_TEST_TASKS))
    ap.add_argument("--per-task-attack", type=int, default=40)
    ap.add_argument("--per-task-benign", type=int, default=40)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    train = [t for t in a.train_tasks.split(",") if t]
    test = [t for t in a.test_tasks.split(",") if t]
    episodes, manifest = build_episodes(
        a.shade_root,
        train_tasks=train,
        test_tasks=test,
        per_task_attack=a.per_task_attack,
        per_task_benign=a.per_task_benign,
        seed=a.seed,
    )
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    n = write_jsonl(out / "episodes.jsonl", (e.to_dict() for e in episodes))
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({"episodes": n, **{k: v for k, v in manifest.items() if k != "dataset_sha256"}}, indent=2))


if __name__ == "__main__":
    main()
