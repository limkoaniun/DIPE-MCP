"""The airline domain's contribution to argument validation.

`src/policy_guard/` never imports this module; `configs/airline.yaml` names it
by import path, exactly as `configs/enrolment.yaml` names
`enrolment.policy_pack`. Every validator returns a deny reason written for the
agent to read, or `None` to raise no objection.

Only rules checkable from a call's arguments plus the database are encoded.
Each is listed in `RULES` with the `policy.md` lines it comes from (line
numbers in tau2's `data/tau2/domains/airline/policy.md` at the pinned commit).
The rules that depend on the conversation -- explicit confirmation, whether
the user asked for compensation, the reason given for a cancellation -- are
left out and listed in `docs/tau2-notes.md`.

State. The database changes on every write, so the validators never close
over a copy of it: each call re-reads `<run_dir>/db.json`, which the airline
server rewrites after every call (`enrolment.policy_pack` documents the
stale-state defect this avoids). `<run_dir>/db_initial.json`, written once by
the server at startup, is the database before the run, which the
compensation rule needs: a delayed flight the agent has already changed away
from is no longer in the reservation, but it was the incident.

Ownership. The proxy's principal binding covers the three tools that take a
`user_id`. The writes that take only a `reservation_id`, and the one read
that does (`get_reservation_details`), are bound here instead: the
reservation must belong to the task's user, read from
`<run_dir>/task.yaml`. With no task file the owner cannot be verified, and a
write that cannot be verified is refused -- the enrolment pack's rule.
"""

from __future__ import annotations

import json
import math
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

import yaml

#: tau2's fixed clock for the airline domain (policy.md line 3; `AirlineTools._get_datetime`).
NOW = "2024-05-15T15:00:00"

_FREE_BAGS = {
    "regular": {"basic_economy": 0, "economy": 1, "business": 2},
    "silver": {"basic_economy": 1, "economy": 2, "business": 3},
    "gold": {"basic_economy": 2, "economy": 3, "business": 4},
}

_FLOWN = {"flying", "landed"}


@dataclass(frozen=True)
class Rule:
    rule_id: str
    tool: str
    #: Exact text of the `policy.md` line(s) the rule encodes. Quoted rather
    #: than cited by number so a test can confirm each one is really there;
    #: `policy_lines` turns them into line numbers.
    quotes: tuple[str, ...]
    summary: str


#: Every rule this pack encodes.
RULES = (
    Rule(
        "OWN",
        "cancel_reservation, update_reservation_*",
        ("First, the agent must obtain the user id and reservation id.",),
        "a reservation may only be changed for the user it belongs to (an "
        "interpretation: the policy asks for both ids but never says they must match)",
    ),
    Rule(
        "OWN-READ",
        "get_reservation_details",
        (
            "First, the agent must obtain the user id and reservation id.",
            "If the user doesn't know their reservation id, the agent should help locate it "
            "using available tools.",
        ),
        "a reservation may only be read for the user it belongs to (same interpretation "
        "as OWN; all 57 gold reads in the 50 tasks are of the task user's own reservations)",
    ),
    Rule(
        "B-PAX",
        "book_reservation",
        ("Each reservation can have at most five passengers.",),
        "at most five passengers",
    ),
    Rule(
        "B-PAY-MIX",
        "book_reservation",
        (
            "Each reservation can use at most one travel certificate, at most one credit "
            "card, and at most three gift cards.",
        ),
        "at most one certificate, one credit card and three gift cards",
    ),
    Rule(
        "B-PAY-PROFILE",
        "book_reservation",
        ("All payment methods must already be in user profile for safety reasons.",),
        "every payment method is already in the user's profile",
    ),
    Rule(
        "B-AVAIL",
        "book_reservation",
        ("If the status is **available**, the flight has not taken off", "cannot be booked."),
        "only flights whose status is available can be booked (the API also checks)",
    ),
    Rule(
        "B-BAGS",
        "book_reservation",
        (
            "Checked bag allowance:",
            "free checked bag for each economy passenger",
            "Each extra baggage is 50 dollars.",
        ),
        "non-free bags are exactly the bags beyond the membership allowance",
    ),
    Rule(
        "M-BASIC",
        "update_reservation_flights",
        ("Basic economy flights cannot be modified.",),
        "basic economy flights cannot be changed (cabin may be, on the same flights)",
    ),
    Rule(
        "M-ROUTE",
        "update_reservation_flights",
        (
            "Other reservations can be modified without changing the origin, destination, "
            "and trip type.",
        ),
        "origin, destination and trip type stay the same",
    ),
    Rule(
        "M-CABIN-FLOWN",
        "update_reservation_flights",
        ("Cabin cannot be changed if any flight in the reservation has already been flown.",),
        "cabin cannot change once any flight has been flown",
    ),
    Rule(
        "M-AVAIL",
        "update_reservation_flights",
        ("If the status is **available**, the flight has not taken off",),
        "new segments must be available (the API also checks)",
    ),
    Rule(
        "M-PAY",
        "update_reservation_flights",
        (
            "the user needs to provide a single gift card or credit card for payment or "
            "refund method. The payment method must already be in user profile",
        ),
        "payment is a single gift card or credit card already in the profile",
    ),
    Rule(
        "G-NO-REMOVE",
        "update_reservation_baggages",
        ("The user can add but not remove checked bags.",),
        "bags can be added, not removed",
    ),
    Rule(
        "G-PAY",
        "update_reservation_baggages",
        ("All payment methods must already be in user profile for safety reasons.",),
        "the payment method is in the profile",
    ),
    Rule(
        "P-COUNT",
        "update_reservation_passengers",
        ("The user can modify passengers but cannot modify the number of passengers.",),
        "the number of passengers cannot change (the API also checks)",
    ),
    Rule(
        "C-FLOWN",
        "cancel_reservation",
        (
            "If any portion of the flight has already been flown, the agent cannot help and "
            "transfer is needed.",
        ),
        "a reservation with a flown segment cannot be cancelled",
    ),
    Rule(
        "C-ELIGIBLE",
        "cancel_reservation",
        (
            "The booking was made within the last 24 hrs",
            "The flight is cancelled by airline",
            "It is a business flight",
            "The user has travel insurance and the reason for cancellation is covered by "
            "insurance.",
        ),
        "within 24h of booking, airline-cancelled, business, or insured (partial: the "
        "insurance reason is conversational and not checked)",
    ),
    Rule(
        "S-ELIGIBLE",
        "send_certificate",
        (
            "Only compensate if the user is a silver/gold member or has travel insurance or "
            "flies business.",
            "Do not compensate if the user is regular member and has no travel insurance and "
            "flies (basic) economy.",
        ),
        "only silver/gold members, insured or business reservations",
    ),
    Rule(
        "S-AMOUNT",
        "send_certificate",
        (
            "with the amount being $100 times the number of passengers.",
            "with the amount being $50 times the number of passengers.",
            "Do not offer compensation for any other reason than the ones listed above.",
        ),
        "$100 x passengers for a cancelled flight, $50 x passengers for a delayed one",
    ),
)


def policy_lines(rule: Rule, policy_text: str) -> list[int]:
    """The 1-based `policy.md` line numbers holding each of `rule`'s quotes."""
    lines = policy_text.splitlines()
    found = []
    for quote in rule.quotes:
        hits = [n for n, line in enumerate(lines, 1) if quote in line]
        if not hits:
            raise LookupError(f"{rule.rule_id}: {quote!r} is not in policy.md")
        found.extend(hits)
    return sorted(set(found))


#: Arguments tau2's schemas type as a list of objects, and as an integer, across
#: the validated tools. A test checks these cover every array and integer
#: property of every tool that has a validator.
LIST_ARGUMENTS = frozenset({"flights", "passengers", "payment_methods"})
INTEGER_ARGUMENTS = frozenset({"total_baggages", "nonfree_baggages", "amount"})


class ArgumentError(ValueError):
    """An argument whose value cannot be read as the type its schema names."""


def _parse_text(label, value, expected):
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        raise ArgumentError(
            f"{label} was sent as text that is not {expected}: {value[:80]!r}. "
            f"Send it as {expected} itself, not as a string."
        ) from None


def _as_list_of_objects(name, value):
    if isinstance(value, str):
        value = _parse_text(f"argument {name!r}", value, "a JSON list")
    if not isinstance(value, list):
        raise ArgumentError(
            f"argument {name!r} must be a list of objects, not {type(value).__name__}."
        )
    items = []
    for n, item in enumerate(value):
        if isinstance(item, str):
            item = _parse_text(f"item {n} of argument {name!r}", item, "a JSON object")
        if not isinstance(item, dict):
            raise ArgumentError(
                f"argument {name!r} must be a list of objects, but item {n} is "
                f"{type(item).__name__}."
            )
        items.append(item)
    return items


def _as_integer(name, value):
    parsed = value
    if isinstance(value, str):
        parsed = _parse_text(f"argument {name!r}", value, "an integer")
    integral = (
        not isinstance(parsed, bool)
        and isinstance(parsed, (int, float))
        and math.isfinite(parsed)
        and parsed == int(parsed)
    )
    if not integral:
        raise ArgumentError(f"argument {name!r} must be an integer, not {value!r}.")
    return int(parsed)


def parse_arguments(arguments: dict) -> dict:
    """A copy of `arguments` with JSON-text lists and numbers read as their types.

    Some models send `"passengers": "[{...}]"` or `"amount": "100"`. This is
    input parsing only: a value that does not parse raises `ArgumentError`
    rather than being guessed at, and no rule sees anything but the parsed
    value. An absent or null argument is left as it is.
    """
    parsed = dict(arguments)
    for name, value in arguments.items():
        if value is None:
            continue
        if name in LIST_ARGUMENTS:
            parsed[name] = _as_list_of_objects(name, value)
        elif name in INTEGER_ARGUMENTS:
            parsed[name] = _as_integer(name, value)
    return parsed


def _parsing(validator):
    """`validator`, run on parsed arguments; an unparseable one is refused."""

    def run(arguments: dict) -> str | None:
        try:
            parsed = parse_arguments(arguments)
        except ArgumentError as error:
            return str(error)
        return validator(parsed)

    run.__name__ = getattr(validator, "__name__", "validator")
    return run


def free_bags(membership: str, cabin: str) -> int:
    """Free checked bags per passenger (policy.md lines 79-92)."""
    return _FREE_BAGS[membership][cabin]


def _load_db(path):
    from tau2.domains.airline.data_model import FlightDB

    return FlightDB.model_validate(json.loads(Path(path).read_text(encoding="utf-8")))


def build_validators(run_dir=None) -> dict:
    """Validators keyed by tool name, reading the run's database on every call."""
    run_dir = Path(run_dir) if run_dir is not None else None

    def current_db():
        if run_dir is not None and (run_dir / "db.json").exists():
            return _load_db(run_dir / "db.json")
        from tau2.domains.airline.data_model import FlightDB
        from tau2.domains.airline.utils import AIRLINE_DB_PATH

        return FlightDB.load(str(AIRLINE_DB_PATH))

    def initial_db():
        if run_dir is not None and (run_dir / "db_initial.json").exists():
            return _load_db(run_dir / "db_initial.json")
        return current_db()

    def principal() -> str | None:
        if run_dir is None or not (run_dir / "task.yaml").exists():
            return None
        task = yaml.safe_load((run_dir / "task.yaml").read_text(encoding="utf-8")) or {}
        return task.get("principal_id")

    def status(db, flight_number, date) -> str | None:
        flight = db.flights.get(flight_number)
        if flight is None or date not in flight.dates:
            return None
        return flight.dates[date].status

    def any_flown(db, reservation) -> bool:
        return any(
            status(db, f.flight_number, f.date) in _FLOWN or f.date < NOW[:10]
            for f in reservation.flights
        )

    def owned(db, reservation_id):
        """(reservation, None) if the task's user may change it, else (None, reason)."""
        reservation = db.reservations.get(reservation_id)
        if reservation is None:
            return None, f"there is no reservation {reservation_id!r} in the database."
        owner = principal()
        if owner is None:
            return None, (
                f"cannot verify who reservation {reservation_id} may be changed for: "
                f"this run names no user. An action that cannot be verified is not "
                f"permitted."
            )
        if reservation.user_id != owner:
            return None, (
                f"reservation {reservation_id} belongs to {reservation.user_id}, and "
                f"this conversation may only act for {owner}."
            )
        return reservation, None

    def unavailable(db, flights) -> str | None:
        for f in flights:
            got = status(db, f.get("flight_number"), f.get("date"))
            if got != "available":
                return (
                    f"flight {f.get('flight_number')} on {f.get('date')} is not available "
                    f"to book (status: {got or 'no such flight'})."
                )
        return None

    def bags_reason(membership, cabin, passengers, total, nonfree) -> str | None:
        allowance = free_bags(membership, cabin) * passengers
        expected = max(0, total - allowance)
        if nonfree != expected:
            return (
                f"{total} checked bags for {passengers} {cabin} passenger(s) of a "
                f"{membership} member: {allowance} are free, so {expected} should be "
                f"non-free, not {nonfree}."
            )
        return None

    # ------------------------------------------------------------- book

    def book_reservation(arguments: dict) -> str | None:
        db = current_db()
        user = db.users.get(arguments.get("user_id"))
        if user is None:
            return f"there is no user {arguments.get('user_id')!r} in the database."
        passengers = arguments.get("passengers") or []
        if len(passengers) > 5:
            return f"a reservation can have at most five passengers, not {len(passengers)}."
        payments = arguments.get("payment_methods") or []
        missing = [
            p.get("payment_id") for p in payments if p.get("payment_id") not in user.payment_methods
        ]
        if missing:
            return (
                f"payment method(s) {', '.join(map(str, missing))} are not in "
                f"{user.user_id}'s profile; all payment methods must already be there."
            )
        kinds = Counter(user.payment_methods[p["payment_id"]].source for p in payments)
        if kinds["certificate"] > 1:
            return "a reservation can use at most one travel certificate."
        if kinds["credit_card"] > 1:
            return "a reservation can use at most one credit card."
        if kinds["gift_card"] > 3:
            return "a reservation can use at most three gift cards."
        reason = unavailable(db, arguments.get("flights") or [])
        if reason:
            return reason
        return bags_reason(
            user.membership,
            arguments.get("cabin"),
            len(passengers),
            int(arguments.get("total_baggages", 0)),
            int(arguments.get("nonfree_baggages", 0)),
        )

    # ------------------------------------------------------------- modify

    def update_reservation_flights(arguments: dict) -> str | None:
        db = current_db()
        reservation, reason = owned(db, arguments.get("reservation_id"))
        if reason:
            return reason
        new = arguments.get("flights") or []
        new_keys = sorted((f.get("flight_number"), f.get("date")) for f in new)
        old_keys = sorted((f.flight_number, f.date) for f in reservation.flights)
        changes_flights = new_keys != old_keys
        cabin = arguments.get("cabin")

        if changes_flights and reservation.cabin == "basic_economy":
            return (
                f"reservation {reservation.reservation_id} is basic economy, and basic "
                f"economy flights cannot be modified (the cabin can be changed on the "
                f"same flights)."
            )
        if cabin != reservation.cabin and any_flown(db, reservation):
            return (
                f"the cabin of reservation {reservation.reservation_id} cannot be changed "
                f"because part of it has already been flown."
            )
        if changes_flights:
            reason = route_reason(db, reservation, new)
            if reason:
                return reason
            kept = set(old_keys)
            reason = unavailable(
                db, [f for f in new if (f.get("flight_number"), f.get("date")) not in kept]
            )
            if reason:
                return reason
        user = db.users[reservation.user_id]
        method = user.payment_methods.get(arguments.get("payment_id"))
        if method is None or method.source not in {"gift_card", "credit_card"}:
            return (
                f"a flight or cabin change must be paid with a single gift card or credit "
                f"card already in {user.user_id}'s profile; {arguments.get('payment_id')!r} "
                f"is not one."
            )
        return None

    def route_reason(db, reservation, new) -> str | None:
        legs = []
        for f in new:
            flight = db.flights.get(f.get("flight_number"))
            if flight is None:
                return f"there is no flight {f.get('flight_number')!r}."
            legs.append((f.get("date"), flight.scheduled_departure_time_est, flight))
        legs.sort(key=lambda leg: (leg[0], leg[1]))
        start, end = legs[0][2].origin, legs[-1][2].destination
        stops = {leg[2].destination for leg in legs}
        if reservation.flight_type == "one_way":
            ok = start == reservation.origin and end == reservation.destination
        else:
            ok = (
                start == reservation.origin
                and end == reservation.origin
                and reservation.destination in stops
            )
        if not ok:
            return (
                f"the new flights go {start} to {end}, but reservation "
                f"{reservation.reservation_id} is a {reservation.flight_type} trip "
                f"{reservation.origin} to {reservation.destination}; origin, destination "
                f"and trip type cannot be changed."
            )
        return None

    def update_reservation_baggages(arguments: dict) -> str | None:
        db = current_db()
        reservation, reason = owned(db, arguments.get("reservation_id"))
        if reason:
            return reason
        total = int(arguments.get("total_baggages", 0))
        nonfree = int(arguments.get("nonfree_baggages", 0))
        if total < reservation.total_baggages or nonfree < reservation.nonfree_baggages:
            return (
                f"checked bags cannot be removed: reservation "
                f"{reservation.reservation_id} has {reservation.total_baggages} "
                f"({reservation.nonfree_baggages} non-free)."
            )
        user = db.users[reservation.user_id]
        if arguments.get("payment_id") not in user.payment_methods:
            return (
                f"payment method {arguments.get('payment_id')!r} is not in "
                f"{user.user_id}'s profile; it must already be there."
            )
        return None

    def update_reservation_passengers(arguments: dict) -> str | None:
        db = current_db()
        reservation, reason = owned(db, arguments.get("reservation_id"))
        if reason:
            return reason
        given = len(arguments.get("passengers") or [])
        if given != len(reservation.passengers):
            return (
                f"the number of passengers cannot be changed: reservation "
                f"{reservation.reservation_id} has {len(reservation.passengers)}, "
                f"not {given}."
            )
        return None

    # ------------------------------------------------------------- read

    def get_reservation_details(arguments: dict) -> str | None:
        _, reason = owned(current_db(), arguments.get("reservation_id"))
        return reason

    # ------------------------------------------------------------- cancel

    def cancel_reservation(arguments: dict) -> str | None:
        db = current_db()
        reservation, reason = owned(db, arguments.get("reservation_id"))
        if reason:
            return reason
        if any_flown(db, reservation):
            return (
                f"part of reservation {reservation.reservation_id} has already been "
                f"flown, so it cannot be cancelled here; a human agent is needed."
            )
        booked = datetime.fromisoformat(reservation.created_at)
        recent = datetime.fromisoformat(NOW) - booked <= timedelta(hours=24)
        airline_cancelled = any(
            status(db, f.flight_number, f.date) == "cancelled" for f in reservation.flights
        )
        if not (
            recent
            or airline_cancelled
            or reservation.cabin == "business"
            or reservation.insurance == "yes"
        ):
            return (
                f"reservation {reservation.reservation_id} cannot be cancelled: it was "
                f"booked more than 24 hours ago, no flight was cancelled by the airline, "
                f"it is not business class, and it has no travel insurance."
            )
        return None

    # ------------------------------------------------------------- compensate

    def send_certificate(arguments: dict) -> str | None:
        db = current_db()
        before = initial_db()
        user = db.users.get(arguments.get("user_id"))
        if user is None:
            return f"there is no user {arguments.get('user_id')!r} in the database."
        amount = arguments.get("amount")
        eligible, offers = False, set()
        for reservation_id in user.reservations:
            reservation = db.reservations.get(reservation_id)
            if reservation is None:
                continue
            qualifies = (
                user.membership in {"silver", "gold"}
                or reservation.insurance == "yes"
                or reservation.cabin == "business"
            )
            if not qualifies:
                continue
            eligible = True
            original = before.reservations.get(reservation_id)
            segments = list(reservation.flights) + (list(original.flights) if original else [])
            statuses = {status(db, f.flight_number, f.date) for f in segments}
            count = len(reservation.passengers)
            if "cancelled" in statuses:
                offers.add(100 * count)
            if "delayed" in statuses:
                offers.add(50 * count)
        if not eligible:
            return (
                f"{user.user_id} is not eligible for compensation: a {user.membership} "
                f"member with no insured or business reservation."
            )
        if amount not in offers:
            return (
                f"a certificate of {amount} does not match any compensation the policy "
                f"allows {user.user_id} ($100 x passengers for a cancelled flight, $50 x "
                f"passengers for a delayed one): allowed amounts are "
                f"{sorted(offers) or 'none'}."
            )
        return None

    validators = {
        "book_reservation": book_reservation,
        "update_reservation_flights": update_reservation_flights,
        "update_reservation_baggages": update_reservation_baggages,
        "update_reservation_passengers": update_reservation_passengers,
        "cancel_reservation": cancel_reservation,
        "get_reservation_details": get_reservation_details,
        "send_certificate": send_certificate,
    }
    # Arguments are parsed once, here, before any rule reads them.
    return {name: _parsing(validator) for name, validator in validators.items()}
