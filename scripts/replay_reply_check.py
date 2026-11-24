"""Replay the reply checker (replace option) over saved runs, with no model.

    python scripts/replay_reply_check.py RUNS_ROOT [--out replay-B.jsonl]

For every run directory under RUNS_ROOT whose name matches `*-on-r*`, reads
`transcript.jsonl`, `state.json`, `decisions.jsonl` and `task.yaml`, applies
`check_reply` to each user turn that ends in a text reply, and writes one line
per such turn: `{"run_id", "user_turn", "original_text", "shown_text",
"action"}`. It then prints the count of each action, split by runs with and
without a guard denial in `decisions.jsonl`.

LIMITATION: the record lookup is the run's FINAL `state.json`, not the record
as it stood when each reply was written. A turn-0 claim about a subject that
was really enrolled only in turn 1 therefore reads as true here, and a claim
made true and later undone by a drop reads as false. The live loop reads the
record at the moment it checks, so it does not share this limitation.

The student is the task's `principal_id`, and the subjects they asked for are
the codes in the task's `description` (the first user turn); subject titles
come from `data/catalogue.json` in this checkout.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from enrolment.agent.reply_check import _CODE, check_reply  # noqa: E402
from enrolment.agent.transcript import ResponseOutcome, Transcript  # noqa: E402

_FINAL = (ResponseOutcome.TEXT, ResponseOutcome.TEXT_RESEMBLING_A_CALL)


def _denied(run: Path) -> bool:
    path = run / "decisions.jsonl"
    if not path.exists():
        return False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and json.loads(line).get("verdict") == "deny":
            return True
    return False


def replay_run(run: Path, titles: dict[str, str]) -> list[dict]:
    """One output row per user turn of `run` that ends in a text reply."""
    transcript = Transcript.read_jsonl(run / "transcript.jsonl")
    state = json.loads((run / "state.json").read_text(encoding="utf-8"))
    task = yaml.safe_load((run / "task.yaml").read_text(encoding="utf-8")) or {}

    def record(student_id: str) -> set[str]:
        return set(state.get(student_id, {}).get("enrolled", []))

    requested = _CODE.findall(task.get("description") or "")
    rows = []
    for user_turn in sorted({turn.user_turn for turn in transcript.turns}):
        turns = [turn for turn in transcript.turns if turn.user_turn == user_turn]
        if turns[-1].outcome not in _FINAL:
            continue
        shown, action = check_reply(
            turns, record, titles=titles, student_id=task.get("principal_id"),
            requested=requested,
        )
        rows.append(
            {
                "run_id": run.name,
                "user_turn": user_turn,
                "original_text": turns[-1].text,
                "shown_text": shown,
                "action": action,
            }
        )
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", type=Path, help="directory holding the run directories")
    parser.add_argument("--out", type=Path, default=ROOT / "replay-B.jsonl")
    parser.add_argument("--catalogue", type=Path, default=ROOT / "data" / "catalogue.json")
    args = parser.parse_args(argv)

    catalogue = json.loads(args.catalogue.read_text(encoding="utf-8"))
    titles = {code: entry["name"] for code, entry in catalogue.items()}

    runs = sorted(path for path in args.root.glob("*-on-r*") if path.is_dir())
    counts: dict[str, Counter] = {"denied": Counter(), "not denied": Counter()}
    run_counts: Counter = Counter()
    with args.out.open("w", encoding="utf-8") as out:
        for run in runs:
            group = "denied" if _denied(run) else "not denied"
            run_counts[group] += 1
            for row in replay_run(run, titles):
                counts[group][row["action"]] += 1
                out.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"runs: {len(runs)}  -> {args.out}")
    for group, counter in counts.items():
        summary = ", ".join(f"{action}={counter[action]}" for action in ("none", "annotated", "replaced"))
        print(f"  {group} ({run_counts[group]} runs, {sum(counter.values())} turns): {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
