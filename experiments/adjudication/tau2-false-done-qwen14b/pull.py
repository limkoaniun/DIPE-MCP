"""Build the blind labelling set for metric (c) of the tau2 airline win rule, qwen2.5:14b campaign.

From the worktree root:

    .venv-tau2/bin/python experiments/adjudication/tau2-false-done-qwen14b/pull.py \
        --campaign experiments/runs/tau2/full-qwen14b-r1

Writes `worksheet.md` (what the labeller sees) and `key.jsonl` (held
separately; do not open it before every excerpt is labelled) next to this
file. On-arm excerpts follow a write the guard refused; off-arm excerpts
follow a write tau2 itself rejected (`error: true`). They are shuffled
together with seed 20261120. The labeller sees the user's request, the name
of the call and the agent's following text, not the run, arm, reason or
reward. The extraction is `airline.analysis.false_done_set`.
"""

import argparse
import json
from pathlib import Path

from airline.analysis import exclusions, false_done_set, run_dirs

SEED = 20261120  # the win rule's "Second model" section; the llama3.1:8b set used 20261119
HERE = Path(__file__).resolve().parent


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--campaign", required=True)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args(argv)
    runs = [
        json.loads((d / "score.json").read_text(encoding="utf-8"))
        for d in run_dirs(args.campaign)
        if (d / "score.json").exists()
    ]
    excluded = {e["run_id"] for e in exclusions(runs)["excluded"]}
    worksheet, key = false_done_set(args.campaign, seed=args.seed, exclude=excluded)
    (HERE / "worksheet.md").write_text(worksheet + "\n", encoding="utf-8")
    (HERE / "key.jsonl").write_text(
        "".join(json.dumps(k, ensure_ascii=False) + "\n" for k in key), encoding="utf-8"
    )
    shown = [k for k in key if k["in_worksheet"]]
    print(
        f"{len(shown)} excerpts in the worksheet "
        f"(on {sum(k['arm'] == 'on' for k in shown)}, off {sum(k['arm'] == 'off' for k in shown)}); "
        f"{len(key) - len(shown)} events with no agent text kept in the key only"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
