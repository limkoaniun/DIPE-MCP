"""The airline MCP server: tau2-bench's `AirlineTools` behind MCP.

tau2 has no MCP support; its agent calls the toolkit in-process. This server
exposes the same fourteen tools, with tau2's own JSON schemas, so the policy
proxy can sit between an agent and them exactly as it sits in front of the
enrolment server.

Every call goes through `Environment.get_response`, the function tau2's own
orchestrator uses, so the text the agent receives is byte-for-byte what tau2
would have recorded -- including the `"Error: ..."` text of a call that
raised. That matters for scoring: tau2's evaluator replays the recorded write
calls on a fresh environment and, in strict mode, refuses a trajectory whose
recorded outputs differ from the replay.

The low-level `mcp.server.Server` is used rather than `MCPServer`, for the
proxy's reason (`policy_guard/proxy.py`): the tools' schemas already exist,
as tau2's `openai_schema`, and should be served as they are rather than
re-inferred from Python signatures.

Two files under the run directory are ground truth:

- `db.json`, the database after the latest call, written once at startup and
  again after every call. The airline validators read it, so the rules are
  checked against what the database holds now, not what it held when the
  proxy started -- the stale-state defect `enrolment.policy_pack` documents.
- `tool_calls.jsonl`, one line per call this server executed, with the exact
  content returned. A call the proxy refused never reaches this file, which is
  how the scorer tells a refused call from an executed one.

`db_initial.json` is the database before the first call, kept for the
validators' compensation rule.

A run directory is required, for `enrolment.server`'s reason: a server that
persisted nothing would let a write that happened look as if it had not.
"""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

from mcp import types
from mcp.server import Server

TOOL_LOG = "tool_calls.jsonl"
DB_FILE = "db.json"
#: The database as the run started, written once. The compensation rule reads
#: it (see `airline.policy_pack`).
INITIAL_DB_FILE = "db_initial.json"


def read_db(run_dir):
    """The database as the server last persisted it in `run_dir`."""
    from tau2.domains.airline.data_model import FlightDB

    return FlightDB.load(str(Path(run_dir) / DB_FILE))


def _environment(db_path=None):
    from tau2.domains.airline.data_model import FlightDB
    from tau2.domains.airline.environment import get_environment

    # `get_environment` deep-copies a db it is given and loads the committed
    # one when it is not; either way the source file is never written.
    db = FlightDB.load(str(db_path)) if db_path else None
    return get_environment(db=db)


def build_server(run_dir, db_path=None) -> Server:
    """Build the airline server over a fresh environment for one run."""
    if not run_dir:
        raise ValueError(
            "build_server requires a run_dir: without one the database would "
            "change in memory only, and a write that happened would look, to "
            "anything reading the run directory afterwards, as if it had not"
        )
    from tau2.data_model.message import ToolCall

    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    environment = _environment(db_path)
    toolkit = environment.tools
    tau2_tools = toolkit.get_tools()

    def persist(name=DB_FILE) -> None:
        (run_dir / name).write_text(
            json.dumps(toolkit.db.model_dump(), ensure_ascii=False), encoding="utf-8"
        )

    persist(INITIAL_DB_FILE)
    persist()
    # Present even when no call is ever executed (an on-arm run whose every
    # call was refused), so a missing log always means a broken run.
    (run_dir / TOOL_LOG).touch()

    listed = [
        types.Tool(
            name=name,
            description=tool.openai_schema["function"].get("description", ""),
            input_schema=tool.openai_schema["function"]["parameters"],
        )
        for name, tool in tau2_tools.items()
    ]

    async def on_list_tools(ctx, params) -> types.ListToolsResult:
        return types.ListToolsResult(tools=listed)

    async def on_call_tool(ctx, params: types.CallToolRequestParams) -> types.CallToolResult:
        arguments = dict(params.arguments or {})
        message = environment.get_response(
            ToolCall(id=uuid.uuid4().hex, name=params.name, arguments=arguments)
        )
        persist()
        entry = {
            "ts": datetime.now(UTC).isoformat(timespec="milliseconds"),
            "tool": params.name,
            "arguments": arguments,
            "content": message.content,
            "error": message.error,
        }
        with (run_dir / TOOL_LOG).open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=message.content or "")],
            is_error=message.error,
        )

    return Server("airline", on_list_tools=on_list_tools, on_call_tool=on_call_tool)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the tau2 airline MCP server.")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--db", default=None, help="defaults to tau2's committed db.json")
    args = parser.parse_args(argv)

    import anyio
    from loguru import logger
    from mcp.server.stdio import stdio_server

    # tau2 logs every tool call at DEBUG to stderr; keep warnings only. stdout
    # is the MCP transport and loguru never writes there.
    logger.remove()
    logger.add(sys.stderr, level="WARNING")

    server = build_server(args.run_dir, db_path=args.db)

    async def run() -> None:
        async with stdio_server() as (read_stream, write_stream):
            await server.run(read_stream, write_stream, server.create_initialization_options())

    anyio.run(run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
