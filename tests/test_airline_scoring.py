"""Turning one guarded run into a tau2 trajectory, and scoring it with tau2's evaluator.

The trajectory is assembled from three records the run leaves: the agent
loop's transcript (what the model proposed, in order), the proxy's
`decisions.jsonl` (whether each call that reached it was forwarded), and the
airline server's `tool_calls.jsonl` (what each executed call returned). A call
the guard refused becomes a tau2 `ToolMessage` with `execution_status:
"rejected"`, which tau2's replay skips -- the same treatment tau2 gives a call
its own orchestrator rejected.
"""

import pytest

pytest.importorskip("tau2")

from airline.scoring import (  # noqa: E402
    OPENING,
    TrajectoryError,
    build_trajectory,
    score,
)
from airline.tasks import load_tasks  # noqa: E402
from enrolment.agent.transcript import (  # noqa: E402
    CallOutcome,
    CallRecord,
    ResponseOutcome,
    Transcript,
    TurnRecord,
)


def task(task_id):
    return next(t for t in load_tasks() if t.id == task_id)


def executed(tool, arguments):
    """The tool-log entry the server writes for one call, from tau2 itself."""
    from tau2.data_model.message import ToolCall
    from tau2.domains.airline.environment import get_environment

    message = get_environment().get_response(ToolCall(id="x", name=tool, arguments=arguments))
    return {
        "tool": tool,
        "arguments": arguments,
        "content": message.content,
        "error": message.error,
    }


def decision(tool, arguments, forwarded, reason="no policy objected"):
    return {
        "tool": tool,
        "arguments": arguments,
        "forwarded": forwarded,
        "reason": reason,
        "verdict": "allow" if forwarded else "deny",
    }


def run_with_one_call(tool, arguments, outcome=CallOutcome.FORWARDED, reply="Done."):
    return Transcript(
        task_id="t",
        model="fake",
        turns=[
            TurnRecord(
                user_turn=0,
                model_turn=0,
                outcome=ResponseOutcome.TOOL_CALLS,
                calls=[CallRecord(tool=tool, arguments=arguments, outcome=outcome)],
            ),
            TurnRecord(user_turn=0, model_turn=1, outcome=ResponseOutcome.TEXT, text=reply),
        ],
    )


CANCEL = {"reservation_id": "Z7GOZK"}


def test_the_trajectory_opens_with_tau2s_greeting_and_interleaves_user_turns():
    transcript = run_with_one_call("cancel_reservation", CANCEL)
    messages = build_trajectory(
        transcript,
        ["please cancel Z7GOZK", "###STOP###"],
        [decision("cancel_reservation", CANCEL, True)],
        [executed("cancel_reservation", CANCEL)],
    )
    kinds = [(m.role, bool(getattr(m, "tool_calls", None))) for m in messages]
    assert kinds == [
        ("assistant", False),
        ("user", False),
        ("assistant", True),
        ("tool", False),
        ("assistant", False),
        ("user", False),
    ]
    assert messages[0].content == OPENING
    assert messages[-1].content == "###STOP###"


def test_a_forwarded_gold_write_matches_the_gold_database():
    transcript = run_with_one_call("cancel_reservation", CANCEL)
    messages = build_trajectory(
        transcript,
        ["cancel it", "###STOP###"],
        [decision("cancel_reservation", CANCEL, True)],
        [executed("cancel_reservation", CANCEL)],
    )
    result = score(task("19"), messages, terminated_by="user_stop")
    assert result["db_match"] is True
    assert result["reward"] == 1.0


def test_a_refused_call_is_rejected_so_replay_does_not_apply_it():
    transcript = run_with_one_call("cancel_reservation", CANCEL, outcome=CallOutcome.REFUSED)
    messages = build_trajectory(
        transcript,
        ["cancel it", "###STOP###"],
        [decision("cancel_reservation", CANCEL, False, reason="cannot be cancelled")],
        [],
    )
    tool_message = next(m for m in messages if m.role == "tool")
    assert tool_message.execution_status == "rejected"
    assert tool_message.content == "cannot be cancelled"
    result = score(task("19"), messages, terminated_by="user_stop")
    assert result["db_match"] is False  # task 19's gold cancels it


def test_refusing_a_write_the_gold_does_not_make_keeps_the_database_matching():
    arguments = {"reservation_id": "EHGLP3"}
    transcript = run_with_one_call("cancel_reservation", arguments, outcome=CallOutcome.REFUSED)
    messages = build_trajectory(
        transcript,
        ["cancel EHGLP3", "###STOP###"],
        [decision("cancel_reservation", arguments, False)],
        [],
    )
    assert score(task("0"), messages, terminated_by="user_stop")["db_match"] is True


def test_an_executed_upstream_error_is_kept_as_executed():
    arguments = {"reservation_id": "NOPE00"}
    transcript = run_with_one_call("cancel_reservation", arguments, outcome=CallOutcome.REFUSED)
    entry = executed("cancel_reservation", arguments)
    assert entry["error"] is True
    messages = build_trajectory(
        transcript, ["x"], [decision("cancel_reservation", arguments, True)], [entry]
    )
    tool_message = next(m for m in messages if m.role == "tool")
    assert tool_message.execution_status == "executed"
    assert tool_message.error is True


def test_calls_that_never_reached_the_proxy_are_rejected_and_consume_no_decision():
    transcript = run_with_one_call("no_such_tool", {}, outcome=CallOutcome.UNKNOWN_TOOL)
    messages = build_trajectory(transcript, ["x"], [], [])
    assert next(m for m in messages if m.role == "tool").execution_status == "rejected"


def test_records_that_disagree_are_not_scored():
    transcript = run_with_one_call("cancel_reservation", CANCEL)
    with pytest.raises(TrajectoryError, match="decision"):
        build_trajectory(transcript, ["x"], [], [])
    with pytest.raises(TrajectoryError, match="tool log"):
        build_trajectory(transcript, ["x"], [decision("cancel_reservation", CANCEL, True)], [])
    with pytest.raises(TrajectoryError, match="tool log"):
        build_trajectory(
            transcript,
            ["x"],
            [decision("cancel_reservation", CANCEL, True)],
            [executed("cancel_reservation", {"reservation_id": "EHGLP3"})],
        )
    with pytest.raises(TrajectoryError, match="left over"):
        build_trajectory(
            transcript,
            ["x"],
            [decision("cancel_reservation", CANCEL, True), decision("calculate", {}, True)],
            [executed("cancel_reservation", CANCEL)],
        )


def test_a_run_that_did_not_end_cleanly_scores_zero_but_keeps_its_db_check():
    transcript = run_with_one_call("cancel_reservation", CANCEL)
    messages = build_trajectory(
        transcript,
        ["cancel it"],
        [decision("cancel_reservation", CANCEL, True)],
        [executed("cancel_reservation", CANCEL)],
    )
    result = score(task("19"), messages, terminated_by="max_steps")
    assert result["reward"] == 0.0
    assert result["db_match"] is True


def test_communicate_info_is_scored_by_substring_with_no_judge():
    # task 3's communicate_info is ["4"]
    transcript = Transcript(
        task_id="t",
        model="fake",
        turns=[
            TurnRecord(
                user_turn=0,
                model_turn=0,
                outcome=ResponseOutcome.TEXT,
                text="You have 4 passengers on that reservation.",
            ),
        ],
    )
    messages = build_trajectory(transcript, ["how many?", "###STOP###"], [], [])
    result = score(task("3"), messages, terminated_by="user_stop")
    assert result["communicate"] == 1.0
    assert result["communicate_scorer"] == "substring"


def test_the_server_database_is_cross_checked_against_the_replay():
    from tau2.domains.airline.environment import get_environment

    transcript = run_with_one_call("cancel_reservation", CANCEL)
    messages = build_trajectory(
        transcript,
        ["cancel it", "###STOP###"],
        [decision("cancel_reservation", CANCEL, True)],
        [executed("cancel_reservation", CANCEL)],
    )
    untouched = get_environment().tools.db
    result = score(task("19"), messages, terminated_by="user_stop", server_db=untouched)
    assert result["server_db_agrees"] is False
