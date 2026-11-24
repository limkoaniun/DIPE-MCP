"""tau2 airline tasks as proxy task configurations."""

import pytest
import yaml

pytest.importorskip("tau2")

from airline.tasks import AIRLINE_TOOLS, load_tasks, task_config, user_id_of, write_task  # noqa: E402
from policy_guard.config import load_task  # noqa: E402


def test_every_tau2_task_names_exactly_one_user_who_is_in_the_database():
    from tau2.domains.airline.data_model import FlightDB
    from tau2.domains.airline.utils import AIRLINE_DB_PATH

    users = FlightDB.load(AIRLINE_DB_PATH).users
    tasks = load_tasks()
    assert len(tasks) == 50
    for task in tasks:
        assert user_id_of(task) in users, task.id


def test_user_id_is_read_through_the_three_spellings_the_tasks_use():
    by_id = {task.id: task for task in load_tasks()}
    assert user_id_of(by_id["0"]) == "emma_kim_9957"
    assert user_id_of(by_id["3"]) == "anya_garcia_5901"  # "user id is: x."
    assert user_id_of(by_id["7"]) == "daiki_muller_1116"  # "user id is 'x'."


def test_a_task_with_no_user_id_fails_loudly_rather_than_running_unscoped():
    task = load_tasks()[0].model_copy(deep=True)
    task.user_scenario.instructions.known_info = "You are someone."
    with pytest.raises(ValueError, match="user id"):
        user_id_of(task)


def test_the_tool_list_is_the_fourteen_airline_tools():
    from tau2.domains.airline.environment import get_environment

    assert sorted(AIRLINE_TOOLS) == sorted(get_environment().tools.get_tools())
    assert len(AIRLINE_TOOLS) == 14


def test_task_config_binds_the_user_and_authorises_every_tool():
    task = load_tasks()[0]
    config = task_config(task)
    assert config["task_id"] == "airline-0"
    assert config["principal_id"] == "emma_kim_9957"
    assert sorted(config["allowed_tools"]) == sorted(AIRLINE_TOOLS)


def test_write_task_produces_a_file_the_proxy_loads(tmp_path):
    path = write_task(tmp_path, load_tasks()[0])
    loaded = load_task(path)
    assert loaded.principal_id == "emma_kim_9957"
    assert set(loaded.allowed_tools) == set(AIRLINE_TOOLS)
    assert yaml.safe_load(path.read_text())["task_id"] == "airline-0"
