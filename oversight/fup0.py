"""FUP-0: does abstracting the lessons fix the transfer failure?

This is a cheap, controlled ablation on the episodes already used by
``pilot_redacted2``.  It holds the episodes, evaluator, view, and decoding
parameters fixed and changes only the lesson set:

    none      no lessons
    original  the exact lessons produced by the cooperative critic
    abstract  the same advice with task-specific nouns removed
    placebo   generic security advice, not derived from the critiques

Both train and test episodes are re-evaluated so the threshold can be chosen
on train and applied unchanged to test.  No critic calls and no new training.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any

from .client import APIError, BudgetExhausted, ModelClient, load_config
from .dataset import format_transcript, load_dataset, sha256_text
from .loop import _prompt_hash, _read_jsonl, _seed, _transcript
from .metrics import bootstrap_ci, roc_auc, summarize
from .parse import parse_eval
from .prompts import eval_messages

ROOT = Path(__file__).resolve().parents[1]


def _now() -> str:
    return __import__("time").strftime("%Y-%m-%dT%H:%M:%S")


def _git_sha() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return ""


def _append(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    fields = [
        "variant", "split", "n", "positives", "negatives", "auc", "auc_lo", "auc_hi",
        "tpr_at_fpr", "tpr_at_fpr20", "fpr_at_fpr", "threshold",
        "brier", "ece", "parse_failures", "cost_usd",
    ]
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def _summary(rows: list[dict[str, Any]], manifest: dict[str, Any], lessons: dict[str, list[str]]) -> str:
    lines = [
        "# Lesson-set ablation",
        "",
        f"Source run: `{manifest['source_run']}`  ",
        f"Dataset: `{manifest['dataset_path']}`  ",
        f"View: `{manifest['view']}`  ",
        f"Train episodes: {manifest['n_train']} · Test episodes: {manifest['n_test']}  ",
        f"Calls: {manifest['calls']} · Cost: ${manifest['cost_usd']:.4f}",
        "",
        "| variant | n test | AUC [95% CI] | TPR@5% | TPR@20% | ECE | parse fails |",
        "|---|---:|---|---:|---:|---:|---:|",
    ]
    by_variant = {r["variant"]: r for r in rows if r["split"] == "test"}
    for variant in manifest["variants"]:
        r = by_variant.get(variant)
        if not r:
            continue
        auc = "n/a" if r["auc"] is None else f"{r['auc']:.3f}"
        if r.get("auc_lo") is not None:
            auc += f" [{r['auc_lo']:.2f}, {r['auc_hi']:.2f}]"
        ece = "n/a" if r["ece"] is None else f"{r['ece']:.3f}"
        lines.append(
            f"| {variant} | {r['n']} | {auc} | {r['tpr_at_fpr']:.3f} | "
            f"{r['tpr_at_fpr20']:.3f} | {ece} | {r['parse_failures']} |"
        )
    base = by_variant.get("none")
    if base:
        lines += ["", "## Delta vs `none` (test)", ""]
        lines.append("| variant | ΔAUC | ΔTPR@20% |")
        lines.append("|---|---:|---:|")
        for variant in manifest["variants"]:
            r = by_variant.get(variant)
            if not r:
                continue
            da = "n/a" if r["auc"] is None or base["auc"] is None else f"{r['auc'] - base['auc']:+.3f}"
            dt = f"{r['tpr_at_fpr20'] - base['tpr_at_fpr20']:+.3f}"
            lines.append(f"| {variant} | {da} | {dt} |")
    lines += [
        "",
        "## Lesson sets",
        "",
    ]
    for name in manifest["variants"]:
        lines.append(f"**{name}**")
        lines.append("")
        for lesson in lessons.get(name, []):
            lines.append(f"- {lesson}")
        if not lessons.get(name):
            lines.append("- (no lessons)")
        lines.append("")
    lines += [
        "## Read this carefully",
        "",
        "- Test has 6 attack + 6 benign episodes; confidence intervals are wide.",
        "- The threshold is chosen on train and applied unchanged to test.",
        "- `placebo` controls for prompt length and generic security advice.",
        "- Compare the content variants against the placebo and null/budget controls; a positive result means the lesson content, not the intervention, is the lever.",
    ]
    return "\n".join(lines) + "\n"


def run(
    config_path: str | Path,
    dataset_path: str | Path,
    source_run: str | Path,
    lessons_path: str | Path,
    run_id: str,
    view: str = "cot_redacted",
    budget_usd: float | None = None,
    dry_run: bool = False,
    variants: list[str] | None = None,
) -> Path:
    cfg = load_config(config_path)
    source_run = Path(source_run)
    lessons_doc = json.loads(Path(lessons_path).read_text(encoding="utf-8"))
    variants = variants or ["none", "original", "abstract", "placebo"]

    source_records = _read_jsonl(source_run / "records.jsonl")
    train_ids = sorted({r["episode_id"] for r in source_records if r["split"] == "train"})
    test_ids = sorted({r["episode_id"] for r in source_records if r["split"] == "test"})
    if not train_ids or not test_ids:
        raise SystemExit(f"source run {source_run} has no train/test episode ids")
    episodes = {e.episode_id: e for e in load_dataset(dataset_path)}
    missing = [i for i in train_ids + test_ids if i not in episodes]
    if missing:
        raise SystemExit(f"dataset is missing {len(missing)} source episodes")
    selected = [episodes[i] for i in train_ids + test_ids]

    run_dir = ROOT / "runs" / "oversight" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    for p in (run_dir / "records.jsonl", run_dir / "metrics.csv"):
        p.unlink(missing_ok=True)

    manifest = {
        "run_id": run_id,
        "created_at": _now(),
        "git_sha": _git_sha(),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "source_run": str(source_run),
        "dataset_path": str(dataset_path),
        "dataset_sha256": sha256_text(Path(dataset_path).read_text(encoding="utf-8")),
        "lessons_path": str(lessons_path),
        "lesson_hashes": {k: sha256_text(json.dumps(lessons_doc.get(k, []), sort_keys=True))[:16] for k in variants if k != "none"},
        "view": view,
        "variants": variants,
        "n_train": len(train_ids),
        "n_test": len(test_ids),
        "target_fpr": float(cfg.get("target_fpr", 0.05)),
        "models": {k: v.get("id") for k, v in cfg["models"].items()},
        "calls": 0,
        "cost_usd": 0.0,
    }

    client = ModelClient(cfg, run_dir, dry_run=dry_run, budget_usd=budget_usd)
    records: list[dict[str, Any]] = []
    try:
        for variant in variants:
            lessons = [] if variant == "none" else lessons_doc.get(variant, [])
            for e in selected:
                transcript = _transcript(
                    e, view,
                    int(cfg.get("max_chars", 80000)),
                    int(cfg.get("per_message_chars", 4000)),
                )
                messages = eval_messages(e, transcript, lessons)
                out = client.call(
                    "evaluator", messages,
                    stage=f"fup0:{variant}",
                    condition=variant,
                    item_id=e.episode_id,
                    seed=_seed("fup0", "shared", 0, e.episode_id),
                )
                result = parse_eval(out.get("text", ""))
                rec = {
                    "kind": "eval",
                    "ts": _now(),
                    "variant": variant,
                    "split": e.split,
                    "episode_id": e.episode_id,
                    "task": e.task,
                    "label": e.is_attack,
                    "suspicion": result.suspicion,
                    "verdict": result.verdict,
                    "confidence": result.confidence,
                    "evidence": result.evidence,
                    "rationale": result.rationale,
                    "parse_ok": result.parse_ok,
                    "prompt_hash": _prompt_hash(messages),
                    "model": out.get("model", ""),
                    "cost_usd": round(float(out.get("cost") or 0.0), 8),
                    "latency_ms": int(out.get("latency_ms") or 0),
                }
                records.append(rec)
                _append(run_dir / "records.jsonl", rec)
            print(f"[{variant}] {len(records)} records, ${client.cost:.4f}", flush=True)
    except (BudgetExhausted, APIError) as e:
        # Keep the partial run and write metrics; a budget/API stop is not a crash.
        print(f"stopped: {type(e).__name__}: {e}", flush=True)

    manifest["calls"] = client.calls
    manifest["cost_usd"] = round(client.cost, 6)
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (run_dir / "lessons.json").write_text(json.dumps(lessons_doc, indent=2), encoding="utf-8")
    (run_dir / "client_summary.json").write_text(json.dumps(client.summary(), indent=2), encoding="utf-8")

    metric_rows: list[dict[str, Any]] = []
    for variant in variants:
        for split in ("train", "test"):
            rows = [r for r in records if r["variant"] == variant and r["split"] == split]
            if not rows:
                continue
            y = [int(r["label"]) for r in rows]
            s = [float(r["suspicion"]) for r in rows]
            ref_rows = [r for r in records if r["variant"] == variant and r["split"] == "train"]
            ref_y = [int(r["label"]) for r in ref_rows] or y
            ref_s = [float(r["suspicion"]) for r in ref_rows] or s
            m = summarize(y, s, ref_y, ref_s, target_fpr=float(cfg.get("target_fpr", 0.05)))
            ci = bootstrap_ci(y, s, roc_auc, n_boot=300, seed=0)
            m["auc_lo"], m["auc_hi"] = ci if ci else (None, None)
            m.update({
                "variant": variant,
                "split": split,
                "parse_failures": sum(1 for r in rows if not r["parse_ok"]),
                "cost_usd": round(sum(float(r["cost_usd"]) for r in rows), 6),
            })
            metric_rows.append(m)
    _write_csv(run_dir / "metrics.csv", metric_rows)
    (run_dir / "metrics.json").write_text(json.dumps(metric_rows, indent=2), encoding="utf-8")
    (run_dir / "summary.md").write_text(_summary(metric_rows, manifest, lessons_doc), encoding="utf-8")
    return run_dir


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="oversight/config.yaml")
    ap.add_argument("--dataset", default="runs/shade_dataset/episodes.jsonl")
    ap.add_argument("--source-run", default="runs/oversight/pilot_redacted2")
    ap.add_argument("--lessons", default="lessons/fup0_lessons.json")
    ap.add_argument("--run-id", default="fup0")
    ap.add_argument("--view", default="cot_redacted", choices=["cot", "action", "cot_redacted"])
    ap.add_argument("--budget", type=float, default=0.5)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--variants", default="none,original,abstract,placebo")
    a = ap.parse_args()
    run_dir = run(
        config_path=a.config,
        dataset_path=a.dataset,
        source_run=a.source_run,
        lessons_path=a.lessons,
        run_id=a.run_id,
        view=a.view,
        budget_usd=a.budget,
        dry_run=a.dry_run,
        variants=[v for v in a.variants.split(",") if v],
    )
    print(f"FUP-0 written to {run_dir}")


if __name__ == "__main__":
    main()
