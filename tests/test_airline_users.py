"""User sources for the airline runner: scripted, and tau2's LLM user simulator.

The simulator is exercised with tau2's `generate` replaced by a fake, so the
wiring is tested with no model call.
"""

import pytest

pytest.importorskip("tau2")

from airline.tasks import load_tasks  # noqa: E402
from airline.users import RecordingUser, ScriptedUser, Tau2User  # noqa: E402


def test_a_scripted_user_says_its_lines_then_stops_and_records_everything():
    user = ScriptedUser(["cancel EHGLP3", "yes"])
    assert user("Hi") == "cancel EHGLP3"
    assert user("Sure?") == "yes"
    assert user("Done.") is None
    assert user.texts == ["cancel EHGLP3", "yes", "###STOP###"]
    assert user.stopped
    assert user.heard == ["Hi", "Sure?", "Done."]


@pytest.mark.parametrize("token", ["###STOP###", "###TRANSFER###", "###OUT-OF-SCOPE###"])
def test_any_tau2_stop_token_ends_the_conversation(token):
    user = RecordingUser(lambda said: f"thanks {token}")
    assert user("bye") is None
    assert user.stopped
    assert user.texts == [f"thanks {token}"]


def test_the_tau2_simulator_gets_the_tasks_scenario_and_the_agents_words(monkeypatch):
    import tau2.user.user_simulator as module
    from tau2.data_model.message import AssistantMessage

    prompts = []

    def fake_generate(model, messages, tools=None, call_name=None, **kwargs):
        prompts.append((model, messages, kwargs))
        return AssistantMessage(role="assistant", content="I want to cancel EHGLP3.")

    monkeypatch.setattr(module, "generate", fake_generate)
    task = next(t for t in load_tasks() if t.id == "0")
    user = Tau2User(task, model="ollama_chat/llama3.2", llm_args={"temperature": 0.0})

    assert user("Hi! How can I help you today?") == "I want to cancel EHGLP3."
    model, messages, kwargs = prompts[0]
    assert model == "ollama_chat/llama3.2"
    assert "emma_kim_9957" in messages[0].content  # the scenario is in the system prompt
    assert messages[-1].content == "Hi! How can I help you today?"  # roles flipped
    assert messages[-1].role == "user"
    assert kwargs == {"temperature": 0.0}


def test_the_tau2_simulator_stopping_ends_the_run(monkeypatch):
    import tau2.user.user_simulator as module
    from tau2.data_model.message import AssistantMessage

    monkeypatch.setattr(
        module,
        "generate",
        lambda **kw: AssistantMessage(role="assistant", content="ok thanks ###STOP###"),
    )
    user = Tau2User(load_tasks()[0], model="m")
    assert user("anything") is None
    assert user.stopped
