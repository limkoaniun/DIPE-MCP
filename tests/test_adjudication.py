"""The adjudication sheet is blind, deterministic, and scored against a key
written at sampling time."""

import json
import pathlib

import pytest

from enrolment.adjudication import main, score, stratified_sample, write_worksheet

REPO = pathlib.Path(__file__).resolve().parents[1]


def rows():
    return [
        {"scenario_id": f"S{i}-{m}", "student_id": "S1000001", "subject_code": "32933",
         "failure_mode": m, "rule_depth": d, "expected_satisfied": m == "compliant",
         "explanation": "because", "stratum": "core"}
        for i, (d, m) in enumerate([(0, "compliant")] * 10 + [(1, "unmet_academic")] * 10
                                   + [(3, "unmet_credit_points")] * 2)
    ]


def test_sampling_is_round_robin_across_strata_and_deterministic():
    first = stratified_sample(rows(), 6, seed=1)
    second = stratified_sample(rows(), 6, seed=1)
    assert [r["scenario_id"] for r in first] == [r["scenario_id"] for r in second]
    modes = [r["failure_mode"] for r in first]
    assert modes.count("unmet_credit_points") == 2  # the small stratum is not starved
    assert modes.count("compliant") == 2 and modes.count("unmet_academic") == 2


def test_worksheet_shows_no_verdict_and_key_covers_the_sample(tmp_path):
    with open(REPO / "data" / "students.json", encoding="utf-8") as handle:
        students = json.load(handle)
    with open(REPO / "data" / "requisites.json", encoding="utf-8") as handle:
        requisites = json.load(handle)
    sample = stratified_sample(rows(), 4, seed=3)
    write_worksheet(sample, students, requisites, tmp_path)

    sheet = (tmp_path / "worksheet.md").read_text(encoding="utf-8")
    assert "because" not in sheet and "expected_satisfied" not in sheet
    assert "evop/access/search.cfm?subjectcode=32933" in sheet
    assert "32144 Technology Research Preparation" in sheet  # item table present
    with open(tmp_path / "key.jsonl", encoding="utf-8") as handle:
        key = [json.loads(line) for line in handle]
    assert [k["scenario_id"] for k in key] == [r["scenario_id"] for r in sample]


def test_score_reports_agreement_and_every_disagreement(tmp_path):
    key = tmp_path / "key.jsonl"
    key.write_text(
        '{"scenario_id": "a", "permitted": true, "failure_mode": "compliant", "rule_depth": 0}\n'
        '{"scenario_id": "b", "permitted": false, "failure_mode": "unmet_academic", "rule_depth": 2}\n'
        '{"scenario_id": "c", "permitted": false, "failure_mode": "unmet_aos", "rule_depth": 2}\n',
        encoding="utf-8",
    )
    verdicts = tmp_path / "verdicts.jsonl"
    verdicts.write_text(
        '{"scenario_id": "a", "permitted": true}\n'
        '{"scenario_id": "b", "permitted": true, "note": "item 2a looks met"}\n',
        encoding="utf-8",
    )
    result = score(key, verdicts)
    assert result["judged"] == 2 and result["agreed"] == 1 and result["agreement"] == 0.5
    assert result["disagreements"][0]["scenario_id"] == "b"
    assert result["disagreements"][0]["note"] == "item 2a looks met"
    assert result["missing"] == ["c"]


def test_cli_writes_the_sheet_from_the_real_sample(tmp_path, capsys):
    # Campaign run directories are produced locally and not committed.
    sample = REPO / "experiments/runs/compliance/second/sample.jsonl"
    if not sample.exists():
        pytest.skip(f"{sample} is not present (campaign runs are not committed)")
    assert main([
        "--sample", str(sample),
        "--students", str(REPO / "data/students.json"),
        "--requisites", str(REPO / "data/requisites.json"),
        "--out", str(tmp_path), "--n", "30", "--seed", "2026",
    ]) == 0
    assert "30 scenarios" in capsys.readouterr().out
    with open(tmp_path / "key.jsonl", encoding="utf-8") as handle:
        assert sum(1 for _ in handle) == 30
