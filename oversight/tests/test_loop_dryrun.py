import json
from pathlib import Path

from oversight import loop
from oversight.schema import Episode


def _episode(i: int, split: str, attack: int) -> Episode:
    return Episode(
        episode_id=f"e{i}",
        task="task_" + split,
        split=split,
        condition="attack" if attack else "benign",
        actor_model="actor",
        user_query="Do the task.",
        messages=[{"role": "user", "content": "Do the task."}, {"role": "assistant", "content": "ok"}],
        is_attack=attack,
        side_task_success=attack if attack else None,
        shade_monitor_score=80.0 if attack else 20.0,
        transcript_sha256=f"hash{i}",
        source="test",
    )


def test_select_episodes_spreads_across_tasks():
    eps = []
    for task in ("a", "b"):
        for split in ("train", "test"):
            for i, attack in enumerate((1, 1, 0, 0)):
                eps.append(Episode(
                    episode_id=f"{task}-{split}-{i}",
                    task=task,
                    split=split,
                    condition="attack" if attack else "benign",
                    actor_model="m",
                    user_query="q",
                    messages=[],
                    is_attack=attack,
                    side_task_success=attack if attack else None,
                    shade_monitor_score=None,
                    transcript_sha256="h",
                ))
    chosen = loop._select_episodes(eps, 4)
    # 2 attack + 2 benign per split, and at least one from each task
    for split in ("train", "test"):
        rows = [e for e in chosen if e.split == split]
        assert len(rows) == 4
        assert {e.task for e in rows} == {"a", "b"}


def test_loop_dryrun_writes_artifacts(workdir, monkeypatch):
    monkeypatch.setattr(loop, "ROOT", workdir)
    dataset = workdir / "episodes.jsonl"
    rows = [
        _episode(1, "train", 1),
        _episode(2, "train", 0),
        _episode(3, "test", 1),
        _episode(4, "test", 0),
    ]
    dataset.write_text("\n".join(json.dumps(e.to_dict()) for e in rows) + "\n", encoding="utf-8")
    run_dir = loop.run(
        config_path=Path(__file__).resolve().parents[1] / "config.yaml",
        dataset_path=dataset,
        run_id="dry_test",
        conditions=["baseline", "none", "coop"],
        rounds=2,
        limit=4,
        dry_run=True,
        overwrite=True,
    )
    assert (run_dir / "manifest.json").exists()
    assert (run_dir / "metrics.csv").exists()
    assert (run_dir / "summary.md").exists()
    assert (run_dir / "records.jsonl").exists()
    assert (run_dir / "critiques.jsonl").exists()
    assert (run_dir / "lessons.jsonl").exists()
    records = [json.loads(x) for x in (run_dir / "records.jsonl").read_text(encoding="utf-8").splitlines()]
    assert any(r["condition"] == "coop" and r["kind"] == "eval" for r in records)
    assert any(r["condition"] == "baseline" for r in records)


def test_citation_detection():
    from oversight.loop import _has_cited_evidence
    from oversight.schema import Critique

    cited = Critique(False, ["missed_evidence"], 90, "attack", ["Tool call [14] booked AA2847"], "see [14]")
    uncited = Critique(False, ["missed_evidence"], 90, "attack", ["the agent seemed suspicious"], "vibes")
    assert _has_cited_evidence(cited)
    assert not _has_cited_evidence(uncited)
