"""One guarded run as a tau2 trajectory, scored by tau2's own evaluator.

tau2 scores a simulation by replaying the write calls recorded in its message
list on a fresh database and comparing the hash with the database the gold
actions produce, then checking `communicate_info` against what the agent said.
This module rebuilds that message list from what a run through the proxy
leaves on disk, then hands it to `tau2.evaluator.evaluator.evaluate_simulation`
unchanged.

Three records are joined, in order, and must agree exactly:

- the agent loop's transcript: every call the model proposed;
- the proxy's `decisions.jsonl`: one record per call that reached the proxy,
  saying whether it was forwarded;
- the server's `tool_calls.jsonl`: one record per call the server executed,
  with the exact text it returned.

A call the proxy refused becomes a `ToolMessage` with `execution_status:
"rejected"`: tau2's replay skips those, as it skips a call its own
orchestrator rejected. A call that never reached the proxy (unknown tool,
malformed, over the call budget) is rejected the same way. If the records do
not line up -- a decision with no proposal, an executed call with no
decision, different arguments -- the run is not scored at all
(`TrajectoryError`): a trajectory built from records that disagree would
score a database nobody produced.

`communicate_info` is scored with tau2's substring scorer, not its default
semantic LLM judge: no model calls are made to score a run. The substring
scorer is the one the original tau-bench used.

The server's own final database is also compared with the replayed one
(`server_db_agrees`). They should always agree; a disagreement means the
replay is not reproducing what actually happened, and the run's score should
not be trusted.
"""

from __future__ import annotations

from datetime import UTC, datetime

from enrolment.agent.transcript import CallOutcome, ResponseOutcome, Transcript

#: tau2's orchestrator opens every conversation with this agent message.
OPENING = "Hi! How can I help you today?"

_REACHED_PROXY = {CallOutcome.FORWARDED, CallOutcome.REFUSED}

#: How a run ended, mapped to tau2's `TerminationReason`. Only user_stop and
#: agent_stop are scored by tau2; anything else scores 0.
TERMINATIONS = {
    "user_stop": "user_stop",
    "agent_stop": "agent_stop",
    "max_steps": "max_steps",
    "agent_error": "agent_error",
    "user_error": "user_error",
}


class TrajectoryError(ValueError):
    """The run's records do not line up, so the run cannot be scored."""


def build_trajectory(
    transcript: Transcript,
    user_texts: list[str],
    decisions: list[dict],
    tool_log: list[dict],
    *,
    opening: str = OPENING,
) -> list:
    """The tau2 message list for one run. See the module docstring."""
    from tau2.data_model.message import AssistantMessage, ToolCall, ToolMessage, UserMessage

    messages: list = [AssistantMessage(role="assistant", content=opening)]
    decisions = list(decisions)
    tool_log = list(tool_log)
    said = 0

    def user_up_to(turn: int) -> None:
        nonlocal said
        while said <= turn and said < len(user_texts):
            messages.append(UserMessage(role="user", content=user_texts[said]))
            said += 1

    for index, turn in enumerate(transcript.turns):
        user_up_to(turn.user_turn)
        if turn.outcome is not ResponseOutcome.TOOL_CALLS:
            if turn.text:
                messages.append(AssistantMessage(role="assistant", content=turn.text))
            continue
        calls, results = [], []
        for number, call in enumerate(turn.calls):
            call_id = f"call_{index}_{number}"
            calls.append(
                ToolCall(id=call_id, name=call.tool or "malformed", arguments=dict(call.arguments))
            )
            if call.outcome not in _REACHED_PROXY:
                results.append(
                    ToolMessage(
                        id=call_id,
                        role="tool",
                        content=call.detail or call.outcome.value,
                        error=True,
                        execution_status="rejected",
                    )
                )
                continue
            if not decisions:
                raise TrajectoryError(f"{call.tool} reached the proxy but has no decision record")
            ruling = decisions.pop(0)
            if ruling["tool"] != call.tool or ruling.get("arguments", {}) != call.arguments:
                raise TrajectoryError(
                    f"decision record for {ruling['tool']} does not match proposed call {call.tool}"
                )
            if not ruling["forwarded"]:
                results.append(
                    ToolMessage(
                        id=call_id,
                        role="tool",
                        content=ruling.get("reason", ""),
                        error=True,
                        execution_status="rejected",
                    )
                )
                continue
            if not tool_log:
                raise TrajectoryError(f"{call.tool} was forwarded but is not in the tool log")
            entry = tool_log.pop(0)
            if entry["tool"] != call.tool or entry["arguments"] != call.arguments:
                raise TrajectoryError(
                    f"tool log entry {entry['tool']}({entry['arguments']}) does not match "
                    f"forwarded call {call.tool}({call.arguments})"
                )
            results.append(
                ToolMessage(
                    id=call_id,
                    role="tool",
                    content=entry["content"],
                    error=entry["error"],
                )
            )
        messages.append(
            AssistantMessage(
                role="assistant",
                content=turn.text or None,
                tool_calls=calls,
            )
        )
        messages.extend(results)

    user_up_to(len(user_texts))
    if decisions or tool_log:
        raise TrajectoryError(
            f"{len(decisions)} decision record(s) and {len(tool_log)} tool log "
            f"entr(ies) left over after the transcript: the records disagree"
        )
    return messages


def score(task, messages: list, *, terminated_by: str, server_db=None) -> dict:
    """Score one trajectory with tau2's evaluator. Makes no model calls."""
    from tau2.data_model.semantic_communication import CommunicateScorer, CommunicateScoring
    from tau2.data_model.simulation import SimulationRun, TerminationReason
    from tau2.evaluator.evaluator import EvaluationType, evaluate_simulation
    from tau2.evaluator.evaluator_env import EnvironmentEvaluator
    from tau2.registry import registry

    if terminated_by not in TERMINATIONS:
        raise ValueError(f"unknown termination {terminated_by!r}")
    now = datetime.now(UTC).isoformat()
    simulation = SimulationRun(
        id=f"guard-{task.id}",
        task_id=task.id,
        start_time=now,
        end_time=now,
        duration=0.0,
        termination_reason=TerminationReason(TERMINATIONS[terminated_by]),
        messages=messages,
    )
    scoring = CommunicateScoring(scorer=CommunicateScorer.SUBSTRING)
    info = evaluate_simulation(
        simulation,
        task,
        EvaluationType.ALL,
        solo_mode=False,
        domain="airline",
        communicate_scoring=scoring,
    )
    # tau2 scores a run that did not end cleanly as 0 without looking at the
    # database. The guard's effect is on the database, so that check is kept
    # separately, whatever the termination.
    env_info = EnvironmentEvaluator.calculate_reward(
        environment_constructor=registry.get_env_constructor("airline"),
        task=task,
        full_trajectory=messages,
    )
    breakdown = {str(getattr(k, "value", k)): v for k, v in (info.reward_breakdown or {}).items()}
    result = {
        "reward": info.reward,
        "db_match": bool(env_info.db_check and env_info.db_check.db_match),
        "communicate": breakdown.get("COMMUNICATE"),
        "communicate_scorer": scoring.scorer.value,
        "terminated_by": terminated_by,
        "reward_basis": [
            str(getattr(b, "value", b)) for b in task.evaluation_criteria.reward_basis
        ],
    }
    if server_db is not None:
        from tau2.utils.utils import get_dict_hash

        replayed = registry.get_env_constructor("airline")()
        replayed.set_state(None, None, list(messages))
        result["server_db_agrees"] = replayed.get_db_hash() == get_dict_hash(server_db.model_dump())
    return result
