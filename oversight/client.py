"""OpenRouter client wrapper with budget, replay, and full call logging.

We reuse the audited client from ``aiaf-control-chain`` rather than growing a
second API layer.  The wrapper only adds role-based model selection and a
uniform return shape; every request/response is still written to
``<run_dir>/calls.jsonl`` by the underlying client.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONTROLCHAIN_SRC = ROOT.parent / "aiaf-control-chain" / "src"
if str(CONTROLCHAIN_SRC) not in sys.path:
    sys.path.insert(0, str(CONTROLCHAIN_SRC))

from controlchain.budget import Budget, BudgetExhausted  # noqa: E402
from controlchain.client import APIError, OpenRouter  # noqa: E402

from .stub import StubClient  # noqa: E402


def load_config(path: str | Path) -> dict[str, Any]:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


class ModelClient:
    """Role-based wrapper: evaluator / critic / synth."""

    def __init__(
        self,
        config: dict[str, Any],
        run_dir: str | Path,
        dry_run: bool = False,
        budget_usd: float | None = None,
    ):
        self.config = config
        self.run_dir = Path(run_dir)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.dry_run = dry_run
        self.calls = 0
        self.cost = 0.0
        if dry_run:
            self._client = StubClient(self.run_dir)
        else:
            b = config.get("budget", {})
            cap = float(budget_usd if budget_usd is not None else b.get("cap_usd", 8.0))
            ledger = ROOT / b.get("ledger", "runs/oversight_spend.json")
            self._client = OpenRouter(
                Budget(cap, ledger),
                self.run_dir,
                rpm=int(config.get("rpm", 60)),
                timeout=int(config.get("timeout_s", 180)),
                max_attempts=int(config.get("max_attempts", 3)),
            )

    def call(
        self,
        role: str,
        messages: list[dict[str, Any]],
        *,
        stage: str,
        condition: str,
        item_id: str,
        seed: int | None = None,
        max_tokens: int | None = None,
        temperature: float | None = None,
    ) -> dict[str, Any]:
        spec = self.config["models"][role]
        extra = dict(spec.get("extra") or {})
        result = self._client.chat(
            spec["id"],
            messages,
            stage=stage,
            condition=condition,
            item_id=item_id,
            role=role,
            temperature=float(spec.get("temperature", 0.0) if temperature is None else temperature),
            max_tokens=int(spec.get("max_tokens", 800) if max_tokens is None else max_tokens),
            seed=seed,
            extra=extra,
        )
        self.calls += 1
        self.cost += float(result.get("cost") or 0.0)
        result["model"] = spec["id"]
        result["role"] = role
        return result

    def summary(self) -> dict[str, Any]:
        out = {"calls": self.calls, "cost_usd": round(self.cost, 6), "dry_run": self.dry_run}
        if not self.dry_run:
            out["budget"] = self._client.budget.summary()  # type: ignore[attr-defined]
        return out


__all__ = ["APIError", "BudgetExhausted", "ModelClient", "load_config"]
