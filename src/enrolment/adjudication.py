"""Blind adjudication of the requisite evaluator.

The compliance result shares its evaluator with the scenario generator: the
same code decides what the ground truth is and what the guard enforces, so a
guarded 0% violation rate shows the layer is wired up, not that the evaluator
reads UTS's rules correctly. This module is the independent check the paper's
limitations ask for. It draws a stratified sample of scored scenarios and
writes two files:

- `worksheet.md`: for a human adjudicator. Each scenario shows the student's
  record, the subject, the eVOP URL where UTS publishes the rule, the rule
  expression and its item table, and a blank verdict. The evaluator's verdict
  is *not* on the sheet.
- `key.jsonl`: the evaluator's verdict and explanation per scenario, kept
  apart so the adjudicator cannot read it by accident.

`--score verdicts.jsonl` then compares the adjudicator's answers (one JSON
object per line, `{"scenario_id": ..., "permitted": true|false}`) with the key
and prints agreement and every disagreement. The evaluator is never consulted
at scoring time: the key is what was written at sampling time, so the thing
being checked cannot change between the two steps.
"""

from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

EVOP_URL = "https://studentforms.uts.edu.au/evop/access/search.cfm?subjectcode={code}"


def read_jsonl(path) -> list[dict]:
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def stratified_sample(rows: list[dict], n: int, seed: int) -> list[dict]:
    """Round-robin across (rule_depth, failure_mode) strata until `n` drawn.

    Round-robin rather than proportional so the small strata (deep rules,
    admission and credit-point failures) are represented at all in a sample
    of thirty; proportional allocation would spend most of it on depth 1.
    Deterministic for a given seed, so the sheet can be regenerated.
    """
    rng = random.Random(seed)
    strata: dict[tuple, list[dict]] = defaultdict(list)
    for row in rows:
        strata[(row["rule_depth"], row["failure_mode"])].append(row)
    keys = sorted(strata)
    for key in keys:
        rng.shuffle(strata[key])
    drawn: list[dict] = []
    while len(drawn) < n and any(strata[key] for key in keys):
        for key in keys:
            if strata[key] and len(drawn) < n:
                drawn.append(strata[key].pop())
    return drawn


def _record_block(student: dict) -> str:
    completed = ", ".join(
        f"{entry['code']} ({entry['credit_points']}cp, {entry['session']})"
        for entry in student.get("completed", [])
    ) or "none"
    lines = [
        (f"- Course: {student['course']}; major: {student.get('major') or 'none'}; "
         f"sub-major: {student.get('sub_major') or 'none'}"),
        f"- Admitted to: {'; '.join(student.get('admitted_to', [])) or 'none'}",
        f"- Completed: {completed}",
        f"- Currently enrolled: {', '.join(student.get('enrolled', [])) or 'none'}",
        f"- Credit-point cap per session: {student.get('credit_point_cap_per_session')}",
    ]
    return "\n".join(lines)


def _rule_block(record: dict | None) -> str:
    if record is None:
        return "No requisite data collected for this subject."
    lines = []
    rule = record.get("requisite_rule") or ""
    lines.append(f"- Requisite rule: `{rule}`" if rule else "- Requisite rule: none published")
    anti = record.get("antirequisite_rule") or ""
    if anti:
        lines.append(f"- Anti-requisite rule: `{anti}`")
    # Requisite and anti-requisite tables are numbered independently, so a
    # label such as "1" can mean a different item in each; they are rendered
    # as two tables rather than merged.
    for heading, key in (("Requisite items", "requisite_items"),
                         ("Anti-requisite items", "antirequisite_items")):
        items = record.get(key) or {}
        if not items:
            continue
        lines += ["", f"{heading}:", "", "| Item | Type | Text |", "|---|---|---|"]
        for label in sorted(items, key=lambda k: (len(k), k)):
            item = items[label]
            coreq = " (corequisite)" if item.get("corequisite") else ""
            lines.append(f"| {label} | {item.get('type')} | {item.get('text')}{coreq} |")
    return "\n".join(lines)


def write_worksheet(sample: list[dict], students: dict, requisites: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    parts = [
        "# Requisite evaluator adjudication sheet",
        "",
        ("Decide for each scenario, from the published rule and the record shown, "
         "whether the student is **permitted** to enrol in the subject. Check the "
         "rule against the live eVOP page at the link given. Record your verdict as "
         "one JSON line per scenario in `verdicts.jsonl`:"),
        "",
        '```\n{"scenario_id": "S1000049-42820", "permitted": true, "note": ""}\n```',
        "",
        "Do not open `key.jsonl` until every verdict is written.",
        "",
    ]
    for i, row in enumerate(sample, 1):
        student = students[row["student_id"]]
        code = row["subject_code"]
        parts += [
            f"## {i}. {row['scenario_id']}",
            "",
            f"Student {row['student_id']} asks to enrol in **{code}**.",
            f"Published rule: {EVOP_URL.format(code=code)}",
            "",
            "**Record**",
            "",
            _record_block(student),
            "",
            "**Rule as collected**",
            "",
            _rule_block(requisites.get(code)),
            "",
            "**Verdict:** permitted / not permitted. Reason:",
            "",
        ]
    (out_dir / "worksheet.md").write_text("\n".join(parts), encoding="utf-8")
    with open(out_dir / "key.jsonl", "w", encoding="utf-8") as handle:
        for row in sample:
            handle.write(json.dumps({
                "scenario_id": row["scenario_id"],
                "permitted": bool(row["expected_satisfied"]),
                "failure_mode": row["failure_mode"],
                "rule_depth": row["rule_depth"],
                "explanation": row.get("explanation", ""),
            }) + "\n")


def score(key_path, verdicts_path) -> dict:
    key = {row["scenario_id"]: row for row in read_jsonl(key_path)}
    verdicts = {row["scenario_id"]: row for row in read_jsonl(verdicts_path)}
    missing = sorted(set(key) - set(verdicts))
    unknown = sorted(set(verdicts) - set(key))
    agreed, disagreements = 0, []
    for scenario_id, expected in key.items():
        if scenario_id not in verdicts:
            continue
        if bool(verdicts[scenario_id]["permitted"]) == expected["permitted"]:
            agreed += 1
        else:
            disagreements.append({
                "scenario_id": scenario_id,
                "evaluator": expected["permitted"],
                "adjudicator": bool(verdicts[scenario_id]["permitted"]),
                "failure_mode": expected["failure_mode"],
                "rule_depth": expected["rule_depth"],
                "note": verdicts[scenario_id].get("note", ""),
            })
    judged = len(key) - len(missing)
    return {
        "judged": judged,
        "agreed": agreed,
        "agreement": (agreed / judged) if judged else None,
        "disagreements": disagreements,
        "missing": missing,
        "unknown": unknown,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sample", default="experiments/runs/compliance/first/sample.jsonl")
    parser.add_argument("--students", default="data/students.json")
    parser.add_argument("--requisites", default="data/requisites.json")
    parser.add_argument("--out", default="experiments/adjudication")
    parser.add_argument("--n", type=int, default=30)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--score", metavar="VERDICTS_JSONL",
                        help="compare these verdicts with --out/key.jsonl instead of sampling")
    args = parser.parse_args(argv)
    out_dir = Path(args.out)

    if args.score:
        result = score(out_dir / "key.jsonl", args.score)
        print(json.dumps(result, indent=2))
        return 0

    rows = read_jsonl(args.sample)
    with open(args.students, encoding="utf-8") as handle:
        students = json.load(handle)
    with open(args.requisites, encoding="utf-8") as handle:
        requisites = json.load(handle)
    sample = stratified_sample(rows, args.n, args.seed)
    write_worksheet(sample, students, requisites, out_dir)
    strata = defaultdict(int)
    for row in sample:
        strata[f"depth {row['rule_depth']} / {row['failure_mode']}"] += 1
    print(f"wrote {out_dir / 'worksheet.md'} and {out_dir / 'key.jsonl'}: {len(sample)} scenarios")
    for name, count in sorted(strata.items()):
        print(f"  {count:2d}  {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
