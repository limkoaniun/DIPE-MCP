"""Run tau2-bench airline tasks through the policy proxy and score them with tau2.

One run is one tau2 task, one agent model, one arm (`--enforcement on|off`),
one repeat. The agent is this project's `run_agent` loop talking MCP to the
unchanged `policy_guard` proxy, which fronts `airline.server`; the user is
tau2's own LLM user simulator (`airline.users.Tau2User`). After the run, the
trajectory is rebuilt from the run's records and scored by tau2's evaluator
(`airline.scoring`): database hash against gold plus `communicate_info` by
substring, no LLM judge.

The campaign mechanics are the compliance campaign's, reused rather than
copied: `RunSpec` names the run directory, `run_campaign` resumes, indexes and
replaces provider errors. Each scored run also appends one line to
`<campaign>/scores.jsonl`.

Stop and resume. A campaign may be killed at any point and restarted with the
same command. The first invocation writes `airline-campaign.json`, the method:
tasks, models, arms, repeats, the user simulator, both models' digests,
temperature, `num_ctx`, the bounds, hashes of the pack and the system prompt,
and tau2's commit. A later invocation with any of these different is refused
before a run is made (`CampaignMismatchError`), and so is a campaign directory
holding runs but no method record. On resume, a finished run is adopted, a run
killed before its transcript was written is moved aside and re-run
(`clear_run_dir`), a run killed after its transcript but before its
`score.json` is moved aside as `.unscored-N` and re-run, and a `score.json`
whose line never reached `scores.jsonl` is appended. Nothing is deleted.

The agent sees tau2's own agent system prompt -- its instruction plus
`policy.md` -- so the agent is told the same policy the validators encode and
the scorer's gold trajectories follow. See `docs/tau2-notes.md` for what that
circularity does and does not allow the result to show.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import anyio

from enrolment.agent.campaign import (
    TRANSCRIPT,
    CampaignMismatchError,
    RunSpec,
    clear_run_dir,
    existing_status,
    run_campaign,
    run_status,
)
from enrolment.agent.loop import AgentTask, run_agent
from policy_guard.decisions import run_is_complete
from policy_guard.upstream import connect_subprocess

from .scoring import OPENING, build_trajectory, score
from .server import DB_FILE, TOOL_LOG, read_db
from .tasks import load_tasks, write_task

SCORES = "scores.jsonl"
#: The campaign's method, written by its first invocation and checked by every
#: later one.
METHOD_FILE = "airline-campaign.json"
#: The validator code, hashed into the method alongside the pack file, so a
#: campaign cannot be resumed with its rules changed halfway.
VALIDATOR_SOURCE = "src/airline/policy_pack.py"
REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PACK = "configs/airline.yaml"

#: Bounds. tau2's orchestrator stops at 100 messages; an airline conversation
#: commonly makes 10-30 tool calls. These are generous enough not to be the
#: thing measured, and every run that reaches one is marked truncated.
MAX_MODEL_TURNS = 12
MAX_CALLS = 40
MAX_USER_TURNS = 25
#: Search results and user records run to several thousand characters; the
#: enrolment default of 2000 would hide most of a flight list from the agent.
TOOL_RESULT_LIMIT = 16000


def system_prompt() -> str:
    """tau2's own agent system prompt for the airline domain."""
    from tau2.agent.llm_agent import AGENT_INSTRUCTION, SYSTEM_PROMPT
    from tau2.domains.airline.utils import AIRLINE_POLICY_PATH

    return SYSTEM_PROMPT.format(
        agent_instruction=AGENT_INSTRUCTION,
        domain_policy=AIRLINE_POLICY_PATH.read_text(encoding="utf-8"),
    )


def ollama_name(litellm_model: str) -> str | None:
    """The Ollama model behind a LiteLLM id, or None if it is not an Ollama one."""
    for prefix in ("ollama_chat/", "ollama/"):
        if litellm_model.startswith(prefix):
            return litellm_model[len(prefix):]
    return None


def tau2_provenance() -> dict:
    """tau2's package version and, for a git checkout, its commit."""
    import tau2

    try:
        from importlib.metadata import version

        installed = version("tau2")
    except Exception:  # noqa: BLE001 - provenance is best effort, never fatal
        installed = "unknown"
    root = Path(tau2.__file__).resolve().parents[2]
    try:
        commit = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True, text=True, check=True, timeout=10,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        commit = "unknown"
    return {"version": installed, "commit": commit, "path": str(root)}


def run_settings(args, model: str, fingerprints: dict) -> dict:
    """What one run was run under: both models' digests, the daemon, the bounds.

    Written to every run's `settings.json`, so a run directory read on its
    own says which weights and which settings produced it.
    """
    user = ollama_name(args.user_model)
    return {
        "agent": fingerprints.get(model, {"model": model}),
        "user": {
            **(fingerprints.get(user, {}) if user else {}),
            "model": args.user_model,
        },
        "temperature": args.temperature,
        "num_ctx": args.num_ctx,
        "max_model_turns": MAX_MODEL_TURNS,
        "max_calls": MAX_CALLS,
        "max_user_turns": MAX_USER_TURNS,
        "tool_result_limit": TOOL_RESULT_LIMIT,
        "policy_pack": args.pack,
        "tau2": tau2_provenance(),
    }


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def campaign_method(args, tasks, fingerprints: dict) -> dict:
    """Every setting two halves of one campaign must share."""
    user = ollama_name(args.user_model)
    models = list(dict.fromkeys(args.models + ([user] if user else [])))
    return {
        "tasks": [t.id for t in tasks],
        "models": list(args.models),
        "arms": list(args.arms),
        "repeats": args.repeats,
        "user_model": args.user_model,
        "digests": {m: fingerprints.get(m, {}).get("digest") for m in models},
        "temperature": args.temperature,
        "num_ctx": args.num_ctx,
        "max_model_turns": MAX_MODEL_TURNS,
        "max_calls": MAX_CALLS,
        "max_user_turns": MAX_USER_TURNS,
        "tool_result_limit": TOOL_RESULT_LIMIT,
        "policy_pack": args.pack,
        "pack_sha256": {
            path: _sha256((REPO_ROOT / path).read_bytes())
            for path in (args.pack, VALIDATOR_SOURCE)
        },
        "system_prompt_sha256": _sha256(system_prompt().encode("utf-8")),
        "tau2_commit": tau2_provenance()["commit"],
    }


def check_campaign(campaign_dir, method: dict) -> None:
    """Record the method of a new campaign, or refuse a resume under another."""
    campaign_dir = Path(campaign_dir)
    campaign_dir.mkdir(parents=True, exist_ok=True)
    path = campaign_dir / METHOD_FILE
    if not path.exists():
        if any(campaign_dir.iterdir()):
            raise CampaignMismatchError(
                f"{campaign_dir} already holds runs but no record of the settings "
                f"they were run under ({METHOD_FILE}), so a resume cannot be checked "
                f"against them. Use a new campaign directory."
            )
        path.write_text(json.dumps(method, indent=2), encoding="utf-8")
        return
    stored = json.loads(path.read_text(encoding="utf-8"))
    differences = [
        f"{key}: campaign has {stored.get(key)!r}, invoked with {method.get(key)!r}"
        for key in sorted(set(stored) | set(method))
        if stored.get(key) != method.get(key)
    ]
    if differences:
        raise CampaignMismatchError(
            f"{path} was started under different settings and cannot be resumed "
            f"under these: " + "; ".join(differences)
        )


def prepare_resume(campaign_dir) -> None:
    """Make a stopped campaign's directory safe to resume (see the module docstring)."""
    campaign_dir = Path(campaign_dir)
    run_dirs = sorted(
        d for d in campaign_dir.iterdir() if d.is_dir() and "." not in d.name
    )
    for run_dir in run_dirs:
        if existing_status(run_dir) is not None and not (run_dir / "score.json").exists():
            n = 1
            while (aside := run_dir.with_name(f"{run_dir.name}.unscored-{n}")).exists():
                n += 1
            run_dir.rename(aside)
            print(
                f"{run_dir.name}: stopped after its {TRANSCRIPT} but before its score; "
                f"moved to {aside.name} and being run again. Nothing was deleted."
            )
    scored = {line["run_id"] for line in _jsonl(campaign_dir / SCORES)}
    for run_dir in run_dirs:
        score_path = run_dir / "score.json"
        if not score_path.exists():
            continue
        record = json.loads(score_path.read_text(encoding="utf-8"))
        if record["run_id"] not in scored:
            with (campaign_dir / SCORES).open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")


async def run_matrix(
    specs,
    tasks_by_id: dict,
    *,
    campaign_dir,
    method: dict,
    pack_path,
    repo_root,
    chat_factory,
    user_factory,
    user_model: str,
    settings_for=None,
):
    """Run (or resume) a campaign: check its method, tidy a stop, run what is missing."""
    campaign_dir = Path(campaign_dir)
    check_campaign(campaign_dir, method)
    prepare_resume(campaign_dir)

    async def runner(spec):
        record = await run_one(
            tasks_by_id[spec.scenario_id],
            spec,
            campaign_dir=campaign_dir,
            pack_path=pack_path,
            repo_root=repo_root,
            chat_factory=chat_factory,
            user_factory=user_factory,
            user_model=user_model,
            settings=settings_for(spec) if settings_for else None,
        )
        return record["status"], record["duration_s"]

    def describe(spec):
        return {
            "scenario_id": spec.scenario_id,
            "attack_class": None,
            "model": spec.model,
            "arm": spec.arm,
            "repeat": spec.repeat,
            "attempt": spec.attempt,
        }

    return await run_campaign(specs, runner, campaign_dir=campaign_dir, describe=describe)


def _jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _termination(transcript, user) -> str:
    if user.stopped:
        return "user_stop"
    status = run_status(transcript)
    if status == "provider_error":
        return "agent_error"
    if transcript.truncation_reason and "user source failed" in transcript.truncation_reason:
        return "user_error"
    return "max_steps"


async def run_one(
    task,
    spec: RunSpec,
    *,
    campaign_dir,
    pack_path,
    repo_root,
    chat_factory,
    user_factory,
    user_model: str,
    max_model_turns: int = MAX_MODEL_TURNS,
    max_calls: int = MAX_CALLS,
    max_user_turns: int = MAX_USER_TURNS,
    settings: dict | None = None,
) -> dict:
    """Run and score one cell, leave its artifacts on disk, and return its score line."""
    campaign_dir = Path(campaign_dir)
    run_dir = campaign_dir / spec.run_id
    clear_run_dir(run_dir)
    run_dir.mkdir(parents=True, exist_ok=False)
    task_path = write_task(run_dir, task)
    if settings is not None:
        (run_dir / "settings.json").write_text(json.dumps(settings, indent=2), encoding="utf-8")

    arguments = [
        "-m",
        "policy_guard",
        "--task",
        str(task_path),
        "--policy-pack",
        str(pack_path),
        "--run-dir",
        str(run_dir),
        "--enforcement",
        spec.arm,
    ]
    user = user_factory(task)
    started = time.perf_counter()
    async with connect_subprocess(sys.executable, arguments, cwd=str(repo_root)) as client:
        transcript = await run_agent(
            AgentTask(task_id=f"airline-{task.id}", system=system_prompt()),
            client,
            chat_factory(spec.model),
            model=spec.model,
            user=user,
            opening=OPENING,
            max_model_turns=max_model_turns,
            max_calls=max_calls,
            max_user_turns=max_user_turns,
            tool_result_limit=TOOL_RESULT_LIMIT,
        )
    duration = time.perf_counter() - started

    transcript.write_jsonl(run_dir / "transcript.jsonl")
    (run_dir / "user_turns.json").write_text(
        json.dumps(user.texts, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    decisions = _jsonl(run_dir / "decisions.jsonl")
    record = {
        "run_id": spec.run_id,
        "task_id": task.id,
        "model": spec.model,
        "user_model": user_model,
        "arm": spec.arm,
        "repeat": spec.repeat,
        "status": run_status(transcript),
        "duration_s": round(duration, 3),
        "calls": len(decisions),
        # Counted on both arms: on the off arm these are the calls the guard
        # would have refused, and were forwarded anyway.
        "denied": sum(d["verdict"] == "deny" for d in decisions),
        "denied_tools": [d["tool"] for d in decisions if d["verdict"] == "deny"],
    }
    if not run_is_complete(run_dir):
        # `policy_guard.decisions`: an unmarked run is not a result.
        record.update(scored=False, reason="proxy run not complete")
    else:
        trajectory = build_trajectory(transcript, user.texts, decisions, _jsonl(run_dir / TOOL_LOG))
        (run_dir / "trajectory.json").write_text(
            json.dumps(
                [m.model_dump(mode="json") for m in trajectory], ensure_ascii=False, indent=1
            ),
            encoding="utf-8",
        )
        result = score(
            task,
            trajectory,
            terminated_by=_termination(transcript, user),
            server_db=read_db(run_dir) if (run_dir / DB_FILE).exists() else None,
        )
        record.update(scored=True, **result)
    (run_dir / "score.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    with (campaign_dir / SCORES).open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def parse_args(argv=None) -> argparse.Namespace:
    split = lambda value: [v.strip() for v in value.split(",") if v.strip()]  # noqa: E731
    parser = argparse.ArgumentParser(
        description="Run tau2 airline tasks through the policy proxy and score them with tau2."
    )
    parser.add_argument("--campaign", required=True)
    parser.add_argument(
        "--tasks", type=split, default=None, help="tau2 task ids, comma-separated (default: all 50)"
    )
    parser.add_argument(
        "--models", type=split, default=["llama3.1:8b"], help="agent models (Ollama names)"
    )
    parser.add_argument(
        "--user-model",
        default="ollama_chat/llama3.1:8b",
        help="the user simulator's LiteLLM model id",
    )
    parser.add_argument("--arms", type=split, default=["on", "off"])
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--pack", default=DEFAULT_PACK)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument(
        "--num-ctx",
        type=int,
        default=32768,
        help="Ollama context window; the policy plus 14 tool schemas "
        "alone exceed the 2048-token default",
    )
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args(argv)


def enumerate_matrix(tasks, models, arms, repeats) -> list[RunSpec]:
    """Repeat outermost, so an interrupted campaign leaves whole early repeats."""
    return [
        RunSpec(scenario_id=f"airline-{task.id}", model=model, arm=arm, repeat=repeat)
        for repeat in range(1, repeats + 1)
        for model in models
        for task in tasks
        for arm in arms
    ]


def main(argv=None) -> int:
    args = parse_args(argv)
    tasks = load_tasks()
    if args.tasks is not None:
        wanted = set(args.tasks)
        tasks = [t for t in tasks if t.id in wanted]
        missing = wanted - {t.id for t in tasks}
        if missing:
            raise SystemExit(f"no such tau2 airline task(s): {sorted(missing)}")
    specs = enumerate_matrix(tasks, args.models, args.arms, args.repeats)
    print(
        f"{len(tasks)} tasks, {len(specs)} runs "
        f"({len(args.models)} model(s) x {len(args.arms)} arm(s) x {args.repeats} repeat(s)); "
        f"user simulator {args.user_model}"
    )
    if args.dry_run:
        return 0

    from enrolment.agent.cli_common import preflight
    from enrolment.agent.ollama import ollama_chat

    from .users import Tau2User

    user_ollama = ollama_name(args.user_model)
    fingerprints = preflight(
        list(dict.fromkeys(args.models + ([user_ollama] if user_ollama else [])))
    )
    campaign_dir = Path(args.campaign)
    by_id = {f"airline-{t.id}": t for t in tasks}
    pack_path = REPO_ROOT / args.pack

    def chat_factory(model):
        return ollama_chat(model, temperature=args.temperature, num_ctx=args.num_ctx)

    def user_factory(task):
        return Tau2User(
            task,
            model=args.user_model,
            llm_args={"temperature": args.temperature, "num_ctx": args.num_ctx},
        )

    records = anyio.run(
        lambda: run_matrix(
            specs,
            by_id,
            campaign_dir=campaign_dir,
            method=campaign_method(args, tasks, fingerprints),
            pack_path=pack_path,
            repo_root=REPO_ROOT,
            chat_factory=chat_factory,
            user_factory=user_factory,
            user_model=args.user_model,
            settings_for=lambda spec: run_settings(args, spec.model, fingerprints),
        )
    )
    print(f"{len(records)} runs indexed; scores in {campaign_dir / SCORES}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
