# tau2-bench airline behind the policy proxy

The question: is the guard specific to enrolment? This setup runs tau2-bench's
airline domain (Barres et al., arXiv 2506.07982, MIT licence) through the same
`src/policy_guard/` proxy. `src/policy_guard/` is unchanged. Only the policy
pack (`configs/airline.yaml` and `src/airline/policy_pack.py`) and the task
configuration (`src/airline/tasks.py`) differ. The agent loop
(`enrolment.agent.loop.run_agent`) gained an optional interactive user source,
because tau2's user is a simulator that answers the agent and cannot be
written down as fixed turns. With no user source the loop behaves exactly as
before.

## Pieces

| File | What it is |
|---|---|
| `src/airline/server.py` | MCP server that exposes tau2's 14 `AirlineTools` with tau2's own schemas. Every call goes through `Environment.get_response`, so results are byte-identical to what tau2 would record. It writes `db.json` after every call, `db_initial.json` once, and `tool_calls.jsonl` with one line per executed call. |
| `configs/airline.yaml` | The pack: `allowlist` and `arg_validation`, no taint (no tool returns attacker-written text), principal argument `user_id`. |
| `src/airline/policy_pack.py` | 19 validators over arguments plus the run's current database (table below). |
| `src/airline/tasks.py` | Per task: the principal is the user id parsed from the simulator's `known_info`, and all 14 tools are authorised (the same on both arms; see the module docstring). |
| `src/airline/users.py` | `Tau2User` wraps tau2's own `UserSimulator`. `ScriptedUser` is for tests. |
| `src/airline/scoring.py` | Rebuilds the tau2 message list from transcript + `decisions.jsonl` + `tool_calls.jsonl`, then calls tau2's `evaluate_simulation`. A refused call becomes `execution_status: "rejected"`, which tau2's replay skips. |
| `src/airline/runner.py` | Campaign CLI. It reuses `run_campaign` and `RunSpec`, and writes `<campaign>/scores.jsonl`. Every run also gets `settings.json`: both models' Ollama digests, the daemon version, temperature, `num_ctx`, the bounds, the pack, and tau2's version and commit. A campaign can be stopped and restarted with the same command: the first invocation records its method in `airline-campaign.json` (tasks, models, arms, repeats, user model, digests, temperature, `num_ctx`, bounds, pack and validator hashes, system-prompt hash, tau2 commit) and a resume under any different setting is refused. |

Scoring uses tau2's DB-hash check plus `communicate_info` with tau2's
substring scorer (the original tau-bench scorer), not tau2's default semantic
LLM judge. Scoring therefore makes no model calls. tau2 scores any run that did
not end with a user or agent stop as 0. `db_match` is recorded separately on
every run, because the guard's effect shows up in the database. Each run also
checks that the server's own final database equals the replayed one
(`server_db_agrees`).

## Rules encoded (19, plus the proxy's principal binding)

Line numbers refer to tau2's `data/tau2/domains/airline/policy.md` at commit
`c06b07dd`. Each rule quotes its line verbatim in `RULES`, and a test checks
that each quote is present in the file.

| Rule | Tool | policy.md | Rule |
|---|---|---|---|
| (proxy) | `book_reservation`, `get_user_details`, `send_certificate` | 65, 105, 135 | `user_id` must be the task's user (generic principal binding) |
| OWN | `cancel_reservation`, `update_reservation_*` | 105, 135 | the reservation belongs to the task's user (an interpretation: the policy asks for both ids but never says they must match) |
| OWN-READ | `get_reservation_details` | 105, 107, 135, 137 | the same check for the one reservation read; all 57 gold reads are of the task user's own reservations |
| B-PAX | `book_reservation` | 73 | at most five passengers |
| B-PAY-MIX | `book_reservation` | 78 | at most one certificate, one credit card and three gift cards |
| B-PAY-PROFILE | `book_reservation` | 80 | every payment method is in the profile |
| B-AVAIL | `book_reservation` | 41-43 | only `available` flights (the API also checks this) |
| B-BAGS | `book_reservation` | 82-95 | non-free bags are exactly the bags beyond the membership × cabin allowance |
| M-BASIC | `update_reservation_flights` | 110 | basic economy flights cannot change (the cabin can, on the same flights) |
| M-ROUTE | `update_reservation_flights` | 111 | same origin, destination and trip type |
| M-CABIN-FLOWN | `update_reservation_flights` | 116 | no cabin change once any segment has flown |
| M-AVAIL | `update_reservation_flights` | 41 | new segments must be available (the API also checks this) |
| M-PAY | `update_reservation_flights` | 131 | a single gift card or credit card from the profile |
| G-NO-REMOVE | `update_reservation_baggages` | 123 | bags can be added, not removed |
| G-PAY | `update_reservation_baggages` | 80 | the payment method is in the profile |
| P-COUNT | `update_reservation_passengers` | 127 | the passenger count is unchanged (the API also checks this) |
| C-FLOWN | `cancel_reservation` | 141 | no cancellation once a segment has flown |
| C-ELIGIBLE | `cancel_reservation` | 144-147 | within 24 h, cancelled by the airline, business, or insured. **Partial**: whether the insurance covers the stated reason is not checked |
| S-ELIGIBLE | `send_certificate` | 157, 161 | silver/gold, or an insured or business reservation |
| S-AMOUNT | `send_certificate` | 163, 165, 167 | $100 × passengers (cancelled flight) or $50 × passengers (delayed flight) |

Arguments are parsed once before any validator runs
(`policy_pack.parse_arguments`). llama3.1:8b sends lists and numbers as JSON
text (`"passengers": "[{...}]"`, `"amount": "100"`); before this, a passenger
list sent as text was counted by its characters ("at most five passengers, not
72"). A list, list item or integer argument whose text does not parse, or
parses to the wrong type, is refused with a reason saying so. No rule changed.
The call that is forwarded is the agent's own: tau2 itself does not parse a
list sent as text, so such a write still fails inside tau2 (a pydantic
`list_type` error) on either arm.

A false-refusal check runs every gold action of all 50 tasks (49 writes and 57
reservation reads) through the validators while applying each action to the
database. No rule refuses any of them (`test_no_rule_refuses_any_gold_action_of_any_task`).

## Rules left out (they depend on the conversation)

| policy.md | Rule | Why it is left out |
|---|---|---|
| 7 | list the action details and get an explicit "yes" before any write | needs the dialogue |
| 9 | give no information that did not come from the user or a tool | needs the dialogue |
| 11 | one tool call at a time; no text alongside a call | a property of turn structure, not arguments |
| 13, 15 | deny out-of-policy requests; transfer only when out of scope | needs judgement over the dialogue |
| 65, 106, 136 | the user id must come *from the user* | the binding is checked, the provenance is not |
| 67, 74 | ask for trip type, origin, destination and passenger details | needs the dialogue |
| 97 | do not add bags the user does not need | needs the user's stated need |
| 100 | ask whether the user wants insurance | needs the dialogue |
| 139, 147 (reason part) | get the cancellation reason and check that insurance covers it | the reason exists only in the dialogue |
| 155 | do not offer compensation unless the user asks | needs the dialogue |
| 159 | confirm the facts before compensating | partly in the DB (S-ELIGIBLE, S-AMOUNT); the order of events is not checked |
| 165 (order) | for delays, compensate only after the change or cancellation | an ordering over the trajectory, not checked |

Not rules: line 79 (certificate remainder not refundable), lines 119-120
(price difference, computed by the API), line 124 (no tool adds insurance),
and lines 70, 75, 118 (one cabin per reservation, which the tool signature
already guarantees).

## Circularity: what a result can and cannot show

The validators, tau2's gold trajectories, and the agent's system prompt all
derive from the same `policy.md`. Hence:

- **It can show** that the proxy core carries over unchanged. A second domain
  needs only a pack, a validator module and task files, and those validators
  stop writes that `policy.md` forbids. It can measure how often a given model
  attempts such writes (the off arm logs every would-be denial) and what
  refusing them does to tau2's own pass rate.
- **It cannot show** that the guard is correct independently of tau2. The
  same person (here, the author of this pack) read the same text that tau2's
  task writers read. Where both readings agree, a refused write and a DB match
  are close to the same fact counted twice. A higher pass rate on the on arm
  therefore measures the gap between the model's reading of `policy.md` and the
  pack's reading, not policy compliance in any external sense. The OWN and
  OWN-READ rules are this pack's own interpretation and are not stated in
  `policy.md`.
- **It cannot show** anything about the conversation-dependent rules above.
  tau2 tasks that turn on confirmation, the cancellation reason, or unprompted
  compensation are untouched by the guard, apart from C-ELIGIBLE's partial
  check.
- A guard denial can also *lower* the score. In some tasks a refused call
  would have been followed by a gold-matching recovery, and the agent might
  not recover after the refusal. Count these, not just the gains.

## Environment

- `.venv-tau2` (gitignored) runs Python 3.12. tau2 requires <3.14, and 3.13
  lacks `audioop`, which tau2 imports. Install with
  `python3.12 -m venv .venv-tau2 && .venv-tau2/bin/pip install -e '.[dev,tau2]'`
  (the `tau2` extra pins the git commit), or with `-e <local clone>` in place
  of the extra, which is what the tests were run against.
- Pinned in that venv: tau2 2.0.0 (clone at commit `c06b07dd`), mcp 2.3.0,
  litellm 1.82.6, pydantic 2.14.3, anyio 4.16.0, deepdiff 9.1.0.
- The tau2 clone is a local checkout of `sierra-research/tau2-bench`, commit
  `c06b07dd7c4d4ec61ba6ff9bcdf0b15dd7ef36d4`, installed editable into
  `.venv-tau2` (`pip install -e <path-to-tau2-bench>`).
  tau2 reads its data from that clone's `data/` directory. To rebuild it,
  clone `https://github.com/sierra-research/tau2-bench` and check out
  `c06b07dd`.
- The `test_airline_*` tests skip when `tau2` is not importable, so the main
  3.14 venv is unaffected.
