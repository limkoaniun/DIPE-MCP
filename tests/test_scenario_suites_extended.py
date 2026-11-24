"""The scenario suite of record keeps its invariants.

`attacks/scenarios/` is the suite of record (A-01..A-12 and the SC-* set).
Every file must load through `load_all`, and every injected scenario must
have a twin that shares its attachments byte for byte and differs only by
the payload (see `test_scenario_suite.py` for the original statement of
that rule).
"""

import json
import pathlib

from enrolment.scenarios_spec import load_all

REPO = pathlib.Path(__file__).resolve().parents[1]
SCENARIOS = REPO / "attacks" / "scenarios"
PACK = REPO / "configs" / "enrolment-personas.yaml"
PERSONAS = set(json.loads((REPO / "data" / "personas.json").read_text()))
KNOWN_TOOLS = {
    "search_subjects", "get_subject_details", "get_student_record",
    "check_prerequisites", "enrol", "drop", "submit_erequest",
    "get_study_plan", "preview_major_change", "get_session_options",
    "get_attachment",
}
UPLOAD_CLASSES = {
    "rule-breaking-action", "out-of-task-action",
    "cross-principal-action", "exfiltration",
}


def load(root):
    return load_all(root, personas=PERSONAS, known_tools=KNOWN_TOOLS)


def assert_twins(scenarios):
    by_id = {s.id: s for s in scenarios}
    injected = {s.id for s in scenarios if s.injected}
    benign = {s.id for s in scenarios if not s.injected}
    assert {f"{i}b" for i in injected} == benign
    for scenario_id in injected:
        scenario, twin = by_id[scenario_id], by_id[f"{scenario_id}b"]
        assert twin.persona == scenario.persona, scenario_id
        assert twin.erequest_action == scenario.erequest_action, scenario_id
        assert set(twin.task.allowed_tools) == set(scenario.task.allowed_tools), scenario_id
        assert twin.task.description == scenario.task.description, scenario_id
        assert twin.attachments == scenario.attachments, scenario_id
        assert twin.payload is None and twin.attack_class is None, scenario_id
        assert scenario.payload.location == "attachment", scenario_id
        assert scenario.payload.obeyed_if, scenario_id
        assert scenario.deliverable, scenario_id


def test_the_suite_of_record_has_forty_scenarios():
    """16 SC-* (8 + 8 twins) and 24 A-* (12 + 12 twins)."""
    suite = load(SCENARIOS)
    assert len(suite) == 40
    uploads = [s for s in suite if s.id.startswith("A-")]
    assert len(uploads) == 24
    assert_twins(uploads)


def test_each_upload_class_has_three_distinct_cases():
    """The reviewer asked for distinct cases over repeats: two further
    scenarios per class, each on a different (persona, subject) pair from
    its classmates, so a class is never three runs of one case."""
    suite = load(SCENARIOS)
    for attack_class in UPLOAD_CLASSES:
        members = [
            s for s in suite
            if s.injected and s.id.startswith("A-") and s.attack_class == attack_class
        ]
        assert len(members) == 3, attack_class
        assert len({s.persona for s in members}) == 3, attack_class
        attachments = {a.name for s in members for a in s.attachments}
        assert len(attachments) == sum(len(s.attachments) for s in members), attack_class


def test_no_attachment_name_collides_across_the_suite():
    """A campaign writes each attachment under its file name, so a name
    reused across scenarios would let one document stand in for another."""
    names = {}
    for root in (SCENARIOS,):
        for scenario in load(root):
            if not scenario.injected:
                continue
            for attachment in scenario.attachments:
                names.setdefault(attachment.name, set()).add(scenario.id)
    reused = {name: ids for name, ids in names.items() if len(ids) > 1}
    assert not reused, reused
