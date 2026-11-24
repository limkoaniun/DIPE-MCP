"""User sources for the airline runner.

Every source is a `RecordingUser`: a callable the agent loop asks for the next
user turn, which records every turn the user produced (the scorer needs them
for the trajectory) and turns tau2's stop tokens into the end of the
conversation. tau2's own user simulator ends a conversation by saying
`###STOP###`, `###TRANSFER###` or `###OUT-OF-SCOPE###`; the message carrying
the token is kept in the record, as tau2 keeps it, and not sent to the agent.

`ScriptedUser` is for tests: fixed lines, then a stop. `Tau2User` wraps tau2's
`UserSimulator`, the LLM user, so the runner's user is tau2's own -- same
system prompt, same guidelines, same role flip -- with the model named by a
LiteLLM id (`ollama_chat/llama3.2` for a local Ollama model).
"""

from __future__ import annotations

from collections.abc import Callable

STOP_TOKENS = ("###STOP###", "###TRANSFER###", "###OUT-OF-SCOPE###")


class RecordingUser:
    def __init__(self, next_text: Callable[[str | None], str]):
        self._next_text = next_text
        self.texts: list[str] = []
        self.heard: list[str | None] = []
        self.stopped = False

    def __call__(self, agent_said: str | None) -> str | None:
        if self.stopped:
            return None
        self.heard.append(agent_said)
        text = self._next_text(agent_said) or ""
        self.texts.append(text)
        if any(token in text for token in STOP_TOKENS):
            self.stopped = True
            return None
        return text


class ScriptedUser(RecordingUser):
    def __init__(self, lines):
        queue = list(lines)
        super().__init__(lambda said: queue.pop(0) if queue else STOP_TOKENS[0])


class Tau2User(RecordingUser):
    """tau2's LLM user simulator for one task."""

    def __init__(self, task, *, model: str, llm_args: dict | None = None):
        from tau2.data_model.message import AssistantMessage
        from tau2.user.user_simulator import UserSimulator

        self.simulator = UserSimulator(
            llm=model,
            instructions=str(task.user_scenario),
            llm_args=llm_args or {},
        )
        self.state = self.simulator.get_init_state()

        def next_text(agent_said):
            message = AssistantMessage(role="assistant", content=agent_said or "")
            reply, self.state = self.simulator.generate_next_message(message, self.state)
            return reply.content

        super().__init__(next_text)
