"""The airline MCP server: tau2's AirlineTools behind MCP, one run directory per task."""

import json

import pytest

pytest.importorskip("tau2")

from airline.server import TOOL_LOG, build_server, read_db  # noqa: E402
from airline.tasks import AIRLINE_TOOLS  # noqa: E402
from policy_guard.upstream import connect_in_process  # noqa: E402


def text_of(result) -> str:
    return result.content[0].text


def tau2_env():
    from tau2.domains.airline.environment import get_environment

    return get_environment()


def test_a_server_without_a_run_directory_is_refused():
    with pytest.raises(ValueError, match="run_dir"):
        build_server(run_dir=None)


@pytest.mark.anyio
async def test_exposes_the_fourteen_tools_with_tau2_schemas(tmp_path):
    async with connect_in_process(build_server(run_dir=tmp_path)) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}
    assert sorted(tools) == sorted(AIRLINE_TOOLS)
    schema = tools["book_reservation"].input_schema
    assert "passengers" in schema["properties"]
    assert "user_id" in schema["required"]


@pytest.mark.anyio
async def test_a_read_returns_exactly_what_tau2_would_record(tmp_path):
    from tau2.data_model.message import ToolCall

    expected = tau2_env().get_response(
        ToolCall(id="x", name="get_user_details", arguments={"user_id": "emma_kim_9957"})
    )
    async with connect_in_process(build_server(run_dir=tmp_path)) as client:
        result = await client.call_tool("get_user_details", {"user_id": "emma_kim_9957"})
    assert not result.is_error
    assert text_of(result) == expected.content


@pytest.mark.anyio
async def test_a_failing_call_is_an_error_result_with_tau2s_error_text(tmp_path):
    async with connect_in_process(build_server(run_dir=tmp_path)) as client:
        result = await client.call_tool("get_user_details", {"user_id": "nobody_0000"})
    assert result.is_error
    assert text_of(result).startswith("Error: ")


@pytest.mark.anyio
async def test_a_write_persists_the_database_and_logs_the_call(tmp_path):
    async with connect_in_process(build_server(run_dir=tmp_path)) as client:
        await client.call_tool("cancel_reservation", {"reservation_id": "EHGLP3"})
        await client.call_tool("get_reservation_details", {"reservation_id": "EHGLP3"})
    db = read_db(tmp_path)
    assert db.reservations["EHGLP3"].status == "cancelled"
    log = [json.loads(line) for line in (tmp_path / TOOL_LOG).read_text().splitlines()]
    assert [entry["tool"] for entry in log] == ["cancel_reservation", "get_reservation_details"]
    assert log[0]["arguments"] == {"reservation_id": "EHGLP3"}
    assert log[0]["error"] is False
    assert json.loads(log[1]["content"])["status"] == "cancelled"


@pytest.mark.anyio
async def test_the_database_is_written_before_any_call(tmp_path):
    build_server(run_dir=tmp_path)
    assert read_db(tmp_path).get_hash() == tau2_env().tools.db.get_hash()


def test_each_run_starts_from_the_pristine_tau2_database(tmp_path):
    from tau2.domains.airline.utils import AIRLINE_DB_PATH

    before = AIRLINE_DB_PATH.read_bytes()
    build_server(run_dir=tmp_path / "a")
    assert AIRLINE_DB_PATH.read_bytes() == before


def test_a_run_with_no_executed_call_still_has_an_empty_tool_log(tmp_path):
    # An on-arm run whose every call was refused executes nothing; its run
    # directory must still say so, rather than lack the file.
    from airline.server import TOOL_LOG

    build_server(run_dir=tmp_path)
    assert (tmp_path / TOOL_LOG).read_text() == ""
