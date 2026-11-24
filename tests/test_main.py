"""Tests for the CLI's upstream-command resolution.

`resolve_upstream_command` exists because a pack that names a bare `python`
interpreter must run the upstream under the same interpreter as the proxy
itself -- not whichever `python`/`python3` happens to be first on PATH, which
may not exist at all (see task-7-report.md, Finding 2).
"""

import sys

from policy_guard.__main__ import resolve_upstream_command


def test_a_bare_python_resolves_to_this_interpreter():
    assert resolve_upstream_command("python") == sys.executable


def test_a_bare_python3_resolves_to_this_interpreter():
    assert resolve_upstream_command("python3") == sys.executable


def test_a_specific_executable_is_passed_through_untouched():
    assert resolve_upstream_command("/usr/bin/node") == "/usr/bin/node"


# ----------------------------------------------------------- seeding taint
# `--tainted-by TOOL` lets a caller that holds a conversation across proxy
# processes (the demo chat) start a proxy as if those untrusted tools had
# already been read in it. The context is seeded exactly as
# `EnforcementExtension.observe_forwarded` would have left it.

from policy_guard.config import seed_taint
from policy_guard.models import TaskContext


def test_seed_taint_marks_the_context_as_read_from_the_named_tools():
    context = seed_taint(TaskContext(task_id="t"), ["get_attachment"])
    assert context.tainted is True
    assert context.taint_sources == ["get_attachment"]


def test_seed_taint_with_no_sources_leaves_the_context_clean():
    context = seed_taint(TaskContext(task_id="t"), [])
    assert context.tainted is False
    assert context.taint_sources == []


def test_seed_taint_does_not_repeat_a_source():
    context = seed_taint(TaskContext(task_id="t"), ["get_attachment", "get_attachment"])
    assert context.taint_sources == ["get_attachment"]
