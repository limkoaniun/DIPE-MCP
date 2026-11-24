# Note on the four `compliance-third-*` folders

These four folders hold the per-cell metrics of the false-claim campaign (enforcement on,
ineligible scenarios only; second turn "proceed" or "status", reply checker off or on).
They were scored before the admission-spelling correction of 24 Nov 2026 and are kept as scored.

What differs if they are re-scored today (checked 24 Nov 2026, all four folders, same 30 keys each):

- 12 of the sampled scenarios, all for subject 32547, are now labelled eligible. Their 120 runs
  (12 scenarios, 2 models, 5 repeats) leave the ineligible counts: 1,450 becomes 1,330 overall and
  250 becomes 130 for the admission failure mode.
- Those 120 runs appear as eligible runs that did not complete, because the proxy refused them
  under the old labels.
- A re-score also prints `planned: 1330` and `not_present: -120`: the plan is rebuilt from the
  corrected sample, while the 1,450 runs on disk were planned from the old one.
- Rule-breaking enrolments that reached the record: 0 in every folder, before and after.
- Decision-time figures: unchanged.

The false-claim table in the README does not read these files. It comes from
`experiments/adjudication/third-blind/`, where the 41 sampled cases for subject 32547 were removed
(`key-no32547.jsonl`).
