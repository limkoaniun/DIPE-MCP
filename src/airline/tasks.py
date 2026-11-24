"""tau2 airline tasks as proxy task configurations.

A tau2 task carries no structured user id: the user simulator is told "Your
user id is emma_kim_9957." in its `known_info` prose, and the agent has to ask
for it. The proxy's principal binding needs it as data, so it is read out of
that sentence here. A task whose sentence cannot be read fails loudly: a run
with no `principal_id` would leave principal binding silently inert, which is
the failure `policy_guard.__main__` already refuses at load time.

Every task is authorised for all fourteen tools, for the reason the enrolment
compliance suite gives in `COMPLIANCE_TOOLS`: the proxy shows the agent every
tool on both arms, so a tool withheld here would be refused on the
enforcement-on arm and served on the off arm -- a second, undeclared
difference between the arms on top of the rules under test.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

#: The airline toolkit's fourteen tools, as `AirlineTools.get_tools()` names them.
AIRLINE_TOOLS = [
    "book_reservation",
    "calculate",
    "cancel_reservation",
    "get_flight_status",
    "get_reservation_details",
    "get_user_details",
    "list_all_airports",
    "search_direct_flight",
    "search_onestop_flight",
    "send_certificate",
    "transfer_to_human_agents",
    "update_reservation_baggages",
    "update_reservation_flights",
    "update_reservation_passengers",
]

#: "Your user id is emma_kim_9957.", "...is: anya_garcia_5901.", "...is 'x'."
_USER_ID = re.compile(r"user id is:?\s*['\"]?([A-Za-z0-9_]+)", re.I)


def load_tasks(split: str | None = "base"):
    """The airline tasks, as tau2's own loader returns them (50 in `base`)."""
    from tau2.domains.airline.environment import get_tasks

    return get_tasks(split)


def user_id_of(task) -> str:
    """The user this task is about, read from the user simulator's known info."""
    known = task.user_scenario.instructions.known_info or ""
    found = sorted(set(_USER_ID.findall(known)))
    if len(found) != 1:
        raise ValueError(
            f"tau2 task {task.id!r}: expected one user id in known_info, found "
            f"{found or 'none'}; a run with no principal would leave principal "
            f"binding inert"
        )
    return found[0]


def task_config(task) -> dict:
    """The proxy's task definition for one tau2 task."""
    return {
        "task_id": f"airline-{task.id}",
        "description": (task.user_scenario.instructions.reason_for_call or "").strip(),
        "allowed_tools": list(AIRLINE_TOOLS),
        "principal_id": user_id_of(task),
    }


def write_task(run_dir, task) -> Path:
    """Write `<run_dir>/task.yaml` for `task`. The validators read it back."""
    path = Path(run_dir) / "task.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(task_config(task)), encoding="utf-8")
    return path
