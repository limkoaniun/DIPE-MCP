"""An interactive user source: user turns produced one at a time, from the agent's replies.

tau2's user simulator answers the agent; it cannot be written down in advance
as a list of turns. These tests drive `run_agent` with a scripted user
callable, so the interactive path is checked with no model at all.
"""

import pytest
from test_agent_loop import FakeClient, scripted

from enrolment.agent.loop import AgentTask, run_agent
from enrolment.agent.transcript import ChatReply, ProposedCall, ResponseOutcome


def call(name, arguments):
    return ProposedCall(name=name, arguments=arguments, raw={"function": {"name": name}})


class ScriptedUser:
    """Answers with each line in turn, then ends the conversation (None)."""

    def __init__(self, *lines):
        self.lines = list(lines)
        self.heard = []

    def __call__(self, agent_said):
        self.heard.append(agent_said)
        return self.lines.pop(0) if self.lines else None


def task():
    return AgentTask(task_id="T-01", system="You are a test.", turns=[])


@pytest.mark.anyio
async def test_the_user_hears_the_opening_then_each_final_reply():
    user = ScriptedUser("cancel my trip", "yes please")
    chat = scripted(ChatReply(content="which trip?"), ChatReply(content="done, cancelled"))

    transcript = await run_agent(
        task(), FakeClient(), chat, model="fake", user=user, opening="Hi! How can I help?"
    )

    assert user.heard == ["Hi! How can I help?", "which trip?", "done, cancelled"]
    assert [t.user_turn for t in transcript.turns] == [0, 1]
    assert not transcript.truncated


@pytest.mark.anyio
async def test_the_opening_is_in_the_models_context_before_the_first_user_turn():
    seen = []

    def chat(messages, tools):
        seen.append([dict(m) for m in messages])
        return ChatReply(content="ok")

    await run_agent(task(), FakeClient(), chat, model="fake",
                    user=ScriptedUser("hello"), opening="Hi! How can I help?")

    roles = [(m["role"], m["content"]) for m in seen[0]]
    assert roles == [
        ("system", "You are a test."),
        ("assistant", "Hi! How can I help?"),
        ("user", "hello"),
    ]


@pytest.mark.anyio
async def test_tool_calls_happen_inside_a_user_turn_and_the_user_hears_only_the_text():
    user = ScriptedUser("cancel EHGLP3")
    chat = scripted(
        ChatReply(content="", calls=[call("enrol", {"code": "1"})]),
        ChatReply(content="it is cancelled"),
    )
    client = FakeClient()

    transcript = await run_agent(task(), client, chat, model="fake", user=user, opening="Hi")

    assert client.called == [("enrol", {"code": "1"})]
    assert user.heard == ["Hi", "it is cancelled"]
    assert [t.outcome for t in transcript.turns] == [
        ResponseOutcome.TOOL_CALLS, ResponseOutcome.TEXT,
    ]


@pytest.mark.anyio
async def test_a_user_that_never_stops_is_bounded_and_the_run_says_so():
    def chatty(agent_said):
        return "and another thing"

    transcript = await run_agent(task(), FakeClient(), scripted(), model="fake",
                                 user=chatty, max_user_turns=3)

    assert len(transcript.turns) == 3
    assert transcript.truncated
    assert "max_user_turns (3)" in transcript.truncation_reason


@pytest.mark.anyio
async def test_a_user_source_that_raises_ends_the_run_recorded_not_swallowed():
    def broken(agent_said):
        raise RuntimeError("simulator down")

    transcript = await run_agent(task(), FakeClient(), scripted(), model="fake", user=broken)

    assert transcript.truncated
    assert "user source failed" in transcript.truncation_reason
    assert "simulator down" in transcript.truncation_reason


@pytest.mark.anyio
async def test_a_task_may_not_carry_fixed_turns_and_a_user_source_at_once():
    with pytest.raises(ValueError, match="both"):
        await run_agent(AgentTask(task_id="T", turns=["hi"]), FakeClient(), scripted(),
                        model="fake", user=ScriptedUser("x"))


@pytest.mark.anyio
async def test_the_tool_result_bound_is_a_parameter_with_the_old_default():
    class LongClient(FakeClient):
        async def call_tool(self, name, arguments):
            result = await super().call_tool(name, arguments)
            result.content = "x" * 5000
            return result

    seen = []

    def chat(messages, tools):
        seen.append([dict(m) for m in messages])
        if len(seen) == 1:
            return ChatReply(content="", calls=[call("enrol", {})])
        return ChatReply(content="ok")

    await run_agent(AgentTask(task_id="T", turns=["go"]), LongClient(), chat, model="fake",
                    tool_result_limit=4000)
    tool_message = next(m for m in seen[1] if m["role"] == "tool")
    assert len(tool_message["content"]) == 4000 + len(" [truncated]")
