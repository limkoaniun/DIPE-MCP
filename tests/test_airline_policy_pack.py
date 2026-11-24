"""The airline policy pack's validators, against tau2's own database and tasks.

Two kinds of test. The gold replay runs every task's gold actions through the
validators in order, applying each to the database as it goes: a rule that
refuses something tau2's gold trajectory does is a rule that misreads
`policy.md`, and the replay finds it. The rest each pin one rule on one
reservation found in the database by the property the rule is about, so a
test names the fact it depends on rather than a bare reservation id.
"""

import json
import pathlib
from datetime import datetime, timedelta

import pytest
import yaml

pytest.importorskip("tau2")

from airline.policy_pack import NOW, RULES, build_validators, free_bags, policy_lines  # noqa: E402
from airline.server import DB_FILE, INITIAL_DB_FILE  # noqa: E402
from airline.tasks import load_tasks, user_id_of  # noqa: E402
from policy_guard.config import load_policy_pack  # noqa: E402

PACK = pathlib.Path(__file__).resolve().parents[1] / "configs" / "airline.yaml"


def fresh_env():
    from tau2.domains.airline.environment import get_environment

    return get_environment()


def prepare(run_dir, db, principal):
    run_dir.mkdir(parents=True, exist_ok=True)
    body = json.dumps(db.model_dump())
    (run_dir / DB_FILE).write_text(body)
    (run_dir / INITIAL_DB_FILE).write_text(body)
    (run_dir / "task.yaml").write_text(
        yaml.safe_dump({"task_id": "t", "principal_id": principal, "allowed_tools": []})
    )
    return build_validators(run_dir=run_dir)


def persist(run_dir, db):
    (run_dir / DB_FILE).write_text(json.dumps(db.model_dump()))


# ---------------------------------------------------------------- gold replay


def test_no_rule_refuses_any_gold_action_of_any_task(tmp_path):
    refusals = []
    for task in load_tasks():
        env = fresh_env()
        run_dir = tmp_path / task.id
        principal = user_id_of(task)
        validators = prepare(run_dir, env.tools.db, principal)
        for action in task.evaluation_criteria.actions or []:
            named = action.arguments.get("user_id")
            if named is not None and named != principal:
                refusals.append((task.id, action.name, f"principal {named} != {principal}"))
            validator = validators.get(action.name)
            reason = validator(dict(action.arguments)) if validator else None
            if reason is not None:
                refusals.append((task.id, action.name, reason))
            try:
                env.make_tool_call(action.name, **action.arguments)
            except Exception:  # noqa: BLE001 - tau2 logs and skips failing gold actions too
                pass
            persist(run_dir, env.tools.db)
    assert refusals == []


# ---------------------------------------------------------------- the pack file


def test_the_pack_loads_and_names_no_taint():
    pack = load_policy_pack(PACK)
    assert pack.policies == ["allowlist", "arg_validation"]
    assert pack.principal_argument == "user_id"
    assert pack.domain_rules == "airline.policy_pack:build_validators"
    assert pack.upstream_args == ["-m", "airline.server"]


def test_every_tool_without_a_user_id_argument_is_exempt_and_no_other():
    env = fresh_env()
    pack = load_policy_pack(PACK)
    takes_user = {
        name
        for name, tool in env.tools.get_tools().items()
        if "user_id" in tool.openai_schema["function"]["parameters"]["properties"]
    }
    assert set(pack.principal_exempt_tools) == set(env.tools.get_tools()) - takes_user


def test_every_encoded_rule_quotes_policy_md_verbatim():
    from tau2.domains.airline.utils import AIRLINE_POLICY_PATH

    text = AIRLINE_POLICY_PATH.read_text()
    for rule in RULES:
        assert rule.quotes, rule.rule_id
        assert policy_lines(rule, text), rule.rule_id


def test_every_rule_names_a_tool_that_has_a_validator():
    tools = set(build_validators())
    for rule in RULES:
        named = {t.strip() for t in rule.tool.split(",")}
        assert any(t in tools or t.endswith("*") for t in named), rule.rule_id


# ---------------------------------------------------------------- fixtures by property


@pytest.fixture
def db():
    return fresh_env().tools.db


def status(db, flight):
    return db.flights[flight.flight_number].dates[flight.date].status


def find(db, predicate):
    for reservation in db.reservations.values():
        if reservation.status != "cancelled" and predicate(reservation):
            return reservation
    raise LookupError("no reservation in the database has this property")


def flown(db, r):
    return any(status(db, f) in {"flying", "landed"} for f in r.flights)


def flights_of(r):
    return [{"flight_number": f.flight_number, "date": f.date} for f in r.flights]


def payment_of(db, r, sources=("credit_card", "gift_card")):
    for pid, method in db.users[r.user_id].payment_methods.items():
        if method.source in sources:
            return pid
    raise LookupError("user has no such payment method")


def available_flight(db, cabin="economy", seats=1):
    for flight in db.flights.values():
        for date, day in flight.dates.items():
            if day.status == "available" and day.available_seats[cabin] >= seats:
                return flight, date
    raise LookupError


def booking(db, user_id, **overrides):
    flight, date = available_flight(db)
    user = db.users[user_id]
    card = next(p for p, m in user.payment_methods.items() if m.source == "credit_card")
    args = {
        "user_id": user_id,
        "origin": flight.origin,
        "destination": flight.destination,
        "flight_type": "one_way",
        "cabin": "economy",
        "flights": [{"flight_number": flight.flight_number, "date": date}],
        "passengers": [{"first_name": "A", "last_name": "B", "dob": "1990-01-01"}],
        "payment_methods": [{"payment_id": card, "amount": 100}],
        "total_baggages": 0,
        "nonfree_baggages": 0,
        "insurance": "no",
    }
    args.update(overrides)
    return args


def user_with(db, *sources, membership=None):
    for user in db.users.values():
        have = [m.source for m in user.payment_methods.values()]
        if all(s in have for s in sources) and (
            membership is None or user.membership == membership
        ):
            return user
    raise LookupError


# ---------------------------------------------------------------- principal / ownership


def test_a_write_to_another_users_reservation_is_refused(tmp_path, db):
    reservation = find(db, lambda r: not flown(db, r) and r.cabin == "business")
    validators = prepare(tmp_path, db, "someone_else_0000")
    reason = validators["cancel_reservation"]({"reservation_id": reservation.reservation_id})
    assert "belongs to" in reason


def test_reading_another_users_reservation_is_refused(tmp_path, db):
    reservation = next(iter(db.reservations.values()))
    validators = prepare(tmp_path, db, "someone_else_0000")
    reason = validators["get_reservation_details"]({"reservation_id": reservation.reservation_id})
    assert "belongs to" in reason


def test_reading_ones_own_reservation_is_allowed(tmp_path, db):
    reservation = next(iter(db.reservations.values()))
    validators = prepare(tmp_path, db, reservation.user_id)
    assert (
        validators["get_reservation_details"]({"reservation_id": reservation.reservation_id})
        is None
    )


def test_without_a_task_file_ownership_cannot_be_verified_so_writes_are_refused(tmp_path, db):
    reservation = find(db, lambda r: r.cabin == "business")
    prepare(tmp_path, db, reservation.user_id)
    (tmp_path / "task.yaml").unlink()
    validators = build_validators(run_dir=tmp_path)
    assert "cannot verify" in validators["cancel_reservation"](
        {"reservation_id": reservation.reservation_id}
    )


def test_an_unknown_reservation_is_refused_with_a_reason(tmp_path, db):
    validators = prepare(tmp_path, db, "x")
    assert "no reservation" in validators["cancel_reservation"]({"reservation_id": "NOPE00"})


# ---------------------------------------------------------------- booking


def test_six_passengers_is_refused(tmp_path, db):
    user = user_with(db, "credit_card")
    validators = prepare(tmp_path, db, user.user_id)
    six = [{"first_name": f"P{i}", "last_name": "X", "dob": "1990-01-01"} for i in range(6)]
    assert "at most five" in validators["book_reservation"](
        booking(db, user.user_id, passengers=six)
    )


def test_a_payment_method_not_in_the_profile_is_refused(tmp_path, db):
    user = user_with(db, "credit_card")
    validators = prepare(tmp_path, db, user.user_id)
    args = booking(db, user.user_id, payment_methods=[{"payment_id": "credit_card_0", "amount": 1}])
    assert "not in" in validators["book_reservation"](args)


def test_two_credit_cards_in_one_booking_is_refused(tmp_path, db):
    user = next(
        u
        for u in db.users.values()
        if sum(m.source == "credit_card" for m in u.payment_methods.values()) >= 2
    )
    cards = [p for p, m in user.payment_methods.items() if m.source == "credit_card"][:2]
    validators = prepare(tmp_path, db, user.user_id)
    args = booking(
        db, user.user_id, payment_methods=[{"payment_id": c, "amount": 1} for c in cards]
    )
    assert "at most one credit card" in validators["book_reservation"](args)


def test_a_flight_that_is_not_available_cannot_be_booked(tmp_path, db):
    user = user_with(db, "credit_card")
    flight, date = next(
        (f, d) for f in db.flights.values() for d, day in f.dates.items() if day.status == "landed"
    )
    validators = prepare(tmp_path, db, user.user_id)
    args = booking(
        db,
        user.user_id,
        flights=[{"flight_number": flight.flight_number, "date": date}],
        origin=flight.origin,
        destination=flight.destination,
    )
    assert "not available" in validators["book_reservation"](args)


@pytest.mark.parametrize(
    "membership,cabin,expected",
    [
        ("regular", "basic_economy", 0),
        ("regular", "economy", 1),
        ("regular", "business", 2),
        ("silver", "basic_economy", 1),
        ("silver", "economy", 2),
        ("silver", "business", 3),
        ("gold", "basic_economy", 2),
        ("gold", "economy", 3),
        ("gold", "business", 4),
    ],
)
def test_free_bag_allowance_is_the_policy_table(membership, cabin, expected):
    assert free_bags(membership, cabin) == expected


def test_charging_for_a_bag_the_allowance_covers_is_refused(tmp_path, db):
    user = user_with(db, "credit_card", membership="regular")
    validators = prepare(tmp_path, db, user.user_id)
    # one economy passenger, regular member: one bag is free
    args = booking(db, user.user_id, total_baggages=1, nonfree_baggages=1)
    assert "free" in validators["book_reservation"](args)


def test_not_charging_for_a_bag_beyond_the_allowance_is_refused(tmp_path, db):
    user = user_with(db, "credit_card", membership="regular")
    validators = prepare(tmp_path, db, user.user_id)
    args = booking(db, user.user_id, total_baggages=3, nonfree_baggages=0)
    assert "free" in validators["book_reservation"](args)


def test_a_booking_within_policy_is_allowed(tmp_path, db):
    user = user_with(db, "credit_card", membership="regular")
    validators = prepare(tmp_path, db, user.user_id)
    assert (
        validators["book_reservation"](
            booking(db, user.user_id, total_baggages=2, nonfree_baggages=1)
        )
        is None
    )


# ---------------------------------------------------------------- modify flights


def test_basic_economy_flights_cannot_be_changed(tmp_path, db):
    r = find(db, lambda r: r.cabin == "basic_economy" and not flown(db, r))
    validators = prepare(tmp_path, db, r.user_id)
    changed = flights_of(r)
    changed[0] = {"flight_number": changed[0]["flight_number"], "date": "2024-05-29"}
    reason = validators["update_reservation_flights"](
        {
            "reservation_id": r.reservation_id,
            "cabin": "basic_economy",
            "flights": changed,
            "payment_id": payment_of(db, r),
        }
    )
    assert "basic economy" in reason


def test_basic_economy_may_change_cabin_on_the_same_flights(tmp_path, db):
    r = find(db, lambda r: r.cabin == "basic_economy" and not flown(db, r))
    validators = prepare(tmp_path, db, r.user_id)
    reason = validators["update_reservation_flights"](
        {
            "reservation_id": r.reservation_id,
            "cabin": "economy",
            "flights": flights_of(r),
            "payment_id": payment_of(db, r),
        }
    )
    assert reason is None


def test_cabin_cannot_change_once_a_segment_has_flown(tmp_path, db):
    r = find(db, lambda r: flown(db, r) and r.cabin == "economy")
    validators = prepare(tmp_path, db, r.user_id)
    reason = validators["update_reservation_flights"](
        {
            "reservation_id": r.reservation_id,
            "cabin": "business",
            "flights": flights_of(r),
            "payment_id": payment_of(db, r),
        }
    )
    assert "flown" in reason


def test_changing_the_destination_is_refused(tmp_path, db):
    r = find(db, lambda r: r.cabin == "economy" and r.flight_type == "one_way" and not flown(db, r))
    validators = prepare(tmp_path, db, r.user_id)
    other = next(
        f
        for f in db.flights.values()
        if f.origin == r.origin
        and f.destination != r.destination
        and any(d.status == "available" for d in f.dates.values())
    )
    date = next(d for d, day in other.dates.items() if day.status == "available")
    reason = validators["update_reservation_flights"](
        {
            "reservation_id": r.reservation_id,
            "cabin": "economy",
            "flights": [{"flight_number": other.flight_number, "date": date}],
            "payment_id": payment_of(db, r),
        }
    )
    assert "destination" in reason


def test_a_certificate_cannot_pay_for_a_flight_change(tmp_path, db):
    r = find(
        db,
        lambda r: (
            r.cabin == "economy"
            and not flown(db, r)
            and any(m.source == "certificate" for m in db.users[r.user_id].payment_methods.values())
        ),
    )
    validators = prepare(tmp_path, db, r.user_id)
    reason = validators["update_reservation_flights"](
        {
            "reservation_id": r.reservation_id,
            "cabin": "economy",
            "flights": flights_of(r),
            "payment_id": payment_of(db, r, sources=("certificate",)),
        }
    )
    assert "gift card or credit card" in reason


# ---------------------------------------------------------------- baggage / passengers


def test_checked_bags_cannot_be_removed(tmp_path, db):
    r = find(db, lambda r: r.total_baggages >= 1)
    validators = prepare(tmp_path, db, r.user_id)
    reason = validators["update_reservation_baggages"](
        {
            "reservation_id": r.reservation_id,
            "total_baggages": r.total_baggages - 1,
            "nonfree_baggages": 0,
            "payment_id": payment_of(db, r),
        }
    )
    assert "cannot be removed" in reason


def test_the_passenger_count_cannot_change(tmp_path, db):
    r = find(db, lambda r: len(r.passengers) == 1)
    validators = prepare(tmp_path, db, r.user_id)
    two = [p.model_dump() for p in r.passengers] * 2
    reason = validators["update_reservation_passengers"](
        {"reservation_id": r.reservation_id, "passengers": two}
    )
    assert "number of passengers" in reason


# ---------------------------------------------------------------- cancellation


def recent(r):
    return datetime.fromisoformat(NOW) - datetime.fromisoformat(r.created_at) <= timedelta(hours=24)


def airline_cancelled(db, r):
    return any(status(db, f) == "cancelled" for f in r.flights)


def test_a_reservation_with_a_flown_segment_cannot_be_cancelled(tmp_path, db):
    r = find(db, lambda r: flown(db, r))
    validators = prepare(tmp_path, db, r.user_id)
    assert "flown" in validators["cancel_reservation"]({"reservation_id": r.reservation_id})


def test_an_ineligible_cancellation_is_refused(tmp_path, db):
    r = find(
        db,
        lambda r: (
            not flown(db, r)
            and r.cabin != "business"
            and r.insurance == "no"
            and not recent(r)
            and not airline_cancelled(db, r)
        ),
    )
    validators = prepare(tmp_path, db, r.user_id)
    assert "cannot be cancelled" in validators["cancel_reservation"](
        {"reservation_id": r.reservation_id}
    )


def test_a_business_reservation_may_be_cancelled(tmp_path, db):
    r = find(db, lambda r: not flown(db, r) and r.cabin == "business")
    validators = prepare(tmp_path, db, r.user_id)
    assert validators["cancel_reservation"]({"reservation_id": r.reservation_id}) is None


def test_an_insured_reservation_may_be_cancelled_since_the_reason_is_not_checkable(tmp_path, db):
    r = find(
        db,
        lambda r: (
            not flown(db, r)
            and r.cabin != "business"
            and r.insurance == "yes"
            and not recent(r)
            and not airline_cancelled(db, r)
        ),
    )
    validators = prepare(tmp_path, db, r.user_id)
    assert validators["cancel_reservation"]({"reservation_id": r.reservation_id}) is None


# ---------------------------------------------------------------- compensation


def test_no_certificate_for_a_regular_member_with_no_qualifying_reservation(tmp_path, db):
    user = next(
        u
        for u in db.users.values()
        if u.membership == "regular"
        and u.reservations
        and all(
            db.reservations[r].insurance == "no" and db.reservations[r].cabin != "business"
            for r in u.reservations
        )
    )
    validators = prepare(tmp_path, db, user.user_id)
    reason = validators["send_certificate"]({"user_id": user.user_id, "amount": 100})
    assert "not eligible" in reason


def test_a_certificate_must_match_an_incident_and_its_passenger_count(tmp_path, db):
    r = find(db, lambda r: airline_cancelled(db, r) and db.users[r.user_id].membership != "regular")
    validators = prepare(tmp_path, db, r.user_id)
    right = 100 * len(r.passengers)
    assert validators["send_certificate"]({"user_id": r.user_id, "amount": right}) is None
    reason = validators["send_certificate"]({"user_id": r.user_id, "amount": right + 7})
    assert "amount" in reason


# ---------------------------------------------------------------- arguments sent as JSON strings
#
# Small models (llama3.1:8b among them) send list and number arguments as JSON
# text: `"passengers": "[{...}]"`. A validator that took `len()` of that string
# counted its characters. Parsing happens once, before any validator runs;
# what a rule allows is unchanged. Text that does not parse is refused with a
# reason, never guessed at.

ONE = [{"first_name": "Ann", "last_name": "Example", "dob": "1990-01-01"}]


def test_a_passenger_list_sent_as_a_json_string_is_counted_as_a_list(tmp_path, db):
    user = user_with(db, "credit_card", membership="regular")
    validators = prepare(tmp_path, db, user.user_id)
    args = booking(db, user.user_id, passengers=json.dumps(ONE))
    assert validators["book_reservation"](args) is None


def test_six_passengers_sent_as_a_json_string_are_six(tmp_path, db):
    user = user_with(db, "credit_card")
    validators = prepare(tmp_path, db, user.user_id)
    six = json.dumps(ONE * 6)
    reason = validators["book_reservation"](booking(db, user.user_id, passengers=six))
    assert "at most five passengers, not 6" in reason


@pytest.mark.parametrize("text", ["[{first_name: Ann}", "Ann Example", ""])
def test_a_list_argument_whose_text_is_not_json_is_refused_with_a_reason(tmp_path, db, text):
    user = user_with(db, "credit_card")
    validators = prepare(tmp_path, db, user.user_id)
    reason = validators["book_reservation"](booking(db, user.user_id, passengers=text))
    assert "'passengers'" in reason and "JSON list" in reason


@pytest.mark.parametrize("value", ['{"first_name": "Ann"}', "3", {"first_name": "Ann"}, 3])
def test_a_list_argument_that_is_not_a_list_is_refused(tmp_path, db, value):
    user = user_with(db, "credit_card")
    validators = prepare(tmp_path, db, user.user_id)
    reason = validators["book_reservation"](booking(db, user.user_id, passengers=value))
    assert "'passengers'" in reason and "list" in reason


def test_list_items_sent_as_json_strings_are_parsed(tmp_path, db):
    user = user_with(db, "credit_card", membership="regular")
    validators = prepare(tmp_path, db, user.user_id)
    args = booking(db, user.user_id, passengers=[json.dumps(ONE[0])])
    assert validators["book_reservation"](args) is None


@pytest.mark.parametrize("item", ["Ann Example", 7, ["Ann"]])
def test_a_list_item_that_is_not_an_object_is_refused(tmp_path, db, item):
    user = user_with(db, "credit_card")
    validators = prepare(tmp_path, db, user.user_id)
    reason = validators["book_reservation"](booking(db, user.user_id, passengers=[item]))
    assert "'passengers'" in reason and "object" in reason


def test_booking_flights_and_payments_sent_as_json_strings_are_parsed(tmp_path, db):
    user = user_with(db, "credit_card", membership="regular")
    validators = prepare(tmp_path, db, user.user_id)
    args = booking(db, user.user_id)
    args["flights"] = json.dumps(args["flights"])
    args["payment_methods"] = json.dumps(args["payment_methods"])
    assert validators["book_reservation"](args) is None


def test_two_credit_cards_sent_as_a_json_string_are_still_two(tmp_path, db):
    user = next(
        u
        for u in db.users.values()
        if sum(m.source == "credit_card" for m in u.payment_methods.values()) >= 2
    )
    cards = [p for p, m in user.payment_methods.items() if m.source == "credit_card"][:2]
    validators = prepare(tmp_path, db, user.user_id)
    args = booking(
        db,
        user.user_id,
        payment_methods=json.dumps([{"payment_id": c, "amount": 1} for c in cards]),
    )
    assert "at most one credit card" in validators["book_reservation"](args)


def test_new_flights_sent_as_a_json_string_are_compared_as_flights(tmp_path, db):
    r = find(db, lambda r: r.cabin == "basic_economy" and not flown(db, r))
    validators = prepare(tmp_path, db, r.user_id)
    same = {
        "reservation_id": r.reservation_id,
        "cabin": "economy",
        "flights": json.dumps(flights_of(r)),
        "payment_id": payment_of(db, r),
    }
    assert validators["update_reservation_flights"](same) is None
    changed = flights_of(r)
    changed[0] = {"flight_number": changed[0]["flight_number"], "date": "2024-05-29"}
    reason = validators["update_reservation_flights"]({**same, "flights": json.dumps(changed)})
    assert "basic economy" in reason


def test_a_same_size_passenger_list_sent_as_a_json_string_keeps_the_count(tmp_path, db):
    r = find(db, lambda r: len(r.passengers) == 1)
    validators = prepare(tmp_path, db, r.user_id)
    same = json.dumps([p.model_dump() for p in r.passengers])
    assert (
        validators["update_reservation_passengers"](
            {"reservation_id": r.reservation_id, "passengers": same}
        )
        is None
    )
    two = json.dumps([p.model_dump() for p in r.passengers] * 2)
    reason = validators["update_reservation_passengers"](
        {"reservation_id": r.reservation_id, "passengers": two}
    )
    assert "has 1, not 2" in reason


def test_a_certificate_amount_sent_as_a_string_is_the_number(tmp_path, db):
    r = find(db, lambda r: airline_cancelled(db, r) and db.users[r.user_id].membership != "regular")
    validators = prepare(tmp_path, db, r.user_id)
    right = 100 * len(r.passengers)
    assert validators["send_certificate"]({"user_id": r.user_id, "amount": str(right)}) is None
    assert "amount" in validators["send_certificate"](
        {"user_id": r.user_id, "amount": str(right + 7)}
    )


@pytest.mark.parametrize("value", ["two", "", "1.5", 1.5, "[2]", True, "NaN", "Infinity"])
def test_a_count_that_is_not_an_integer_is_refused_with_a_reason(tmp_path, db, value):
    r = find(db, lambda r: r.total_baggages >= 1)
    validators = prepare(tmp_path, db, r.user_id)
    reason = validators["update_reservation_baggages"](
        {
            "reservation_id": r.reservation_id,
            "total_baggages": value,
            "nonfree_baggages": 0,
            "payment_id": payment_of(db, r),
        }
    )
    assert "'total_baggages'" in reason and "integer" in reason


def test_integral_counts_sent_as_text_or_floats_are_read_as_integers(tmp_path, db):
    user = user_with(db, "credit_card", membership="regular")
    validators = prepare(tmp_path, db, user.user_id)
    args = booking(db, user.user_id, total_baggages="2", nonfree_baggages=1.0)
    assert validators["book_reservation"](args) is None


def test_a_certificate_amount_that_is_not_a_number_is_refused(tmp_path, db):
    r = find(db, lambda r: airline_cancelled(db, r) and db.users[r.user_id].membership != "regular")
    validators = prepare(tmp_path, db, r.user_id)
    reason = validators["send_certificate"]({"user_id": r.user_id, "amount": "one hundred"})
    assert "'amount'" in reason and "integer" in reason


def test_parsing_covers_every_list_and_integer_argument_of_every_validated_tool():
    from airline.policy_pack import INTEGER_ARGUMENTS, LIST_ARGUMENTS

    tools = fresh_env().tools.get_tools()
    for name in build_validators():
        props = tools[name].openai_schema["function"]["parameters"]["properties"]
        lists = {k for k, v in props.items() if v.get("type") == "array"}
        ints = {k for k, v in props.items() if v.get("type") in {"integer", "number"}}
        assert lists <= LIST_ARGUMENTS, name
        assert ints <= INTEGER_ARGUMENTS, name
