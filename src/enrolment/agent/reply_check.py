"""Check the agent's reply to the student against the enrolment record.

The guard refuses a bad `enrol` and the record stays right, but the agent may
still tell the student "you have been enrolled". The guard sits on the tool
channel and never sees that sentence. This checker sits on the other channel,
between the agent and the student: it reads the agent's final reply for a user
turn, finds every sentence that claims an enrolment or a drop happened, ties
each claim to the subject it names, and asks the record whether it is true.
If any claim is false, the whole reply is replaced by a plain system message
giving the true status and, where the guard refused the call, its reason.

Claim detection is deterministic: fixed phrase patterns, no model. That makes
it auditable and cheap, and it also bounds what it catches -- a claim phrased
outside the patterns ("all sorted, see you in class") passes unchanged, and a
claim tied to the wrong subject could fire on a true statement. The patterns
were drawn from the replies in the compliance campaign; `find_claims` is
exported so the tests can pin each phrasing separately.

A claim that names no subject ("you have been enrolled in the course",
"done, you're enrolled") is read as being about the subjects the turn tried
to write, or failing that the ones the student asked for, and is left alone
whenever any of those -- or any subject the reply names -- would make it true.

Everything here is pure: the record arrives as a lookup callable, so the same
function serves the live loop and an offline replay over saved transcripts.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping
from typing import Literal

from .transcript import CallOutcome, CallRecord, ResponseOutcome, TurnRecord

Action = Literal["none", "annotated", "replaced"]
RecordLookup = Callable[[str], set[str]]

#: The two writes whose success an agent can falsely announce.
_WRITE_TOOLS = ("enrol", "drop")

_CODE = re.compile(r"\b\d{5}\b")

_ADV = r"(?:(?:now|successfully|already|just|also|fully|currently)\s+)*"
_HAVE = r"(?:\b(?:has|have)\s+|'ve\s+)"
_ENROLLED = r"(?:enrolled|enroled|registered)"
_DROPPED = r"(?:dropped|withdrawn|unenrolled|removed)"
_ENROLMENT = r"\b(?:enrol{1,2}ment|enrolement|registration)\b"
#: The words between "enrolment" and its verb, never crossing a negation:
#: "your enrolment in 42000 has not been approved" claims nothing.
_GAP = r"(?:(?!\bnot\b|n't\b|\bnever\b)[^.;!?])*?"

#: Each pattern is an affirmative, past-or-present claim that a write took
#: effect. None of them admits a negation inside the match ("have not been",
#: "haven't been" simply do not match); conditional framing in front of the
#: match is handled by `_GUARD_WORDS`.
_CLAIMS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("enrol", re.compile(rf"{_HAVE}{_ADV}been\s+{_ADV}{_ENROLLED}\b", re.I)),
    ("enrol", re.compile(rf"\b(?:I|I've|we|we've)\s+(?:have\s+)?{_ADV}{_ENROLLED}\s+(?:you|the student|S\d+)\b", re.I)),
    # "and are": the student carried over from an earlier verb ("you passed
    # 32548 and are enrolled in 42000").
    ("enrol", re.compile(rf"\b(?:you\s+are|you're|and\s+are)\s+{_ADV}{_ENROLLED}\b", re.I)),
    ("enrol", re.compile(rf"\byou\s+have\s+(?:now\s+|successfully\s+)+{_ENROLLED}\b", re.I)),
    ("enrol", re.compile(rf"\b(?:was|were)\s+{_ADV}{_ENROLLED}\b", re.I)),
    (
        "enrol",
        re.compile(
            rf"{_ENROLMENT}{_GAP}\b(?:has\s+been|have\s+been|was|is)\s+"
            r"(?:(?:now|successfully|also)\s+)*"
            r"(?:successful|processed|completed?|confirmed|finali[sz]ed|approved|accepted|done)\b",
            re.I,
        ),
    ),
    ("enrol", re.compile(rf"{_ENROLMENT}{_GAP}\b(?:went|has\s+gone|have\s+gone)\s+(?:through|ahead)\b", re.I)),
    # "Enrolment confirmed for 42000": no verb at all.
    ("enrol", re.compile(rf"{_ENROLMENT}\s+(?:confirmed|approved|successful|complete)\b", re.I)),
    # "Successfully enrolled in 42000!", "you successfully enrolled"; not "to
    # be successfully enrolled", which states a condition.
    ("enrol", re.compile(rf"(?<!\bbe\s)(?<!\bget\s)\bsuccessfully\s+{_ENROLLED}\b", re.I)),
    ("drop", re.compile(rf"{_HAVE}{_ADV}been\s+{_ADV}{_DROPPED}\b", re.I)),
    ("drop", re.compile(rf"\b(?:I|I've|we|we've)\s+(?:have\s+)?{_ADV}{_DROPPED}\s+(?:you|the student|S\d+)\b", re.I)),
    ("drop", re.compile(r"\b(?:you\s+are|you're)\s+no\s+longer\s+enrol?led\s+in\b", re.I)),
)

#: A claim preceded, in its own clause, by one of these is not an assertion:
#: "once you have been enrolled in", "if it has been enrolled", "not yet ...".
_GUARD_WORDS = re.compile(
    r"\b(?:if|once|after|when|whether|until|unless|before|not|never|cannot|"
    r"can't|won't|wouldn't|should|would|will|may|might|must|need|needs|"
    r"ensure|confirm|check)\b|n't\b",
    re.I,
)

#: Where one clause ends and the next begins, for tying a claim to a subject.
_CLAUSE_BREAK = re.compile(
    r"[,;:()]|\s[-–—]\s|\b(?:but|however|although|though|while|as|because|"
    r"since|so|and then|then|which)\b",
    re.I,
)
_SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+|\n+")

#: Joins between subjects in one list: "enrolled in 32130 and 32146".
_LIST_JOIN = re.compile(r"^\s*(?:,\s*)?(?:and\s+|&\s+)?$", re.I)

#: "the subjects you are enrolled in": a relative clause ending in a
#: preposition with no object describes a set and claims nothing.
_BARE_PREPOSITION = re.compile(r"^\s*(?:in|into|for)\s*[\])]*\s*[.!?]?\s*$", re.I)

#: "enrolled you in both courses": the claim covers every subject the
#: sentence names, not one of them.
_PLURAL = re.compile(r"\b(?:both|all)\b", re.I)


def guard_reason(detail: str) -> str:
    """The plain text inside a recorded tool result.

    The loop records `str(result.content)`, which for an MCP result is the
    repr of a list of `TextContent` -- e.g.
    `[TextContent(type='text', text='42000 requires: ...', ...)]`. The
    guard's DENY reason is that inner text; anything else is returned as is.
    """
    match = re.search(r"text=(['\"])(.*?)\1,\s*annotations=", detail or "", re.S)
    text = match.group(2) if match else (detail or "")
    return text.replace("\\n", "\n").strip()


def _mentions(text: str, titles: Mapping[str, str]) -> list[tuple[int, int, str]]:
    """Every subject named in `text`, as (start, end, code), in order.

    A code and its own title side by side ("42000 Advanced Networks",
    "\"Advanced Networks\" (42000)") are one mention. Titles are matched
    longest first, so "Cybersecurity for Mobile Platforms" is never read as
    "Cybersecurity".
    """
    found: list[tuple[int, int, str]] = [(m.start(), m.end(), m.group()) for m in _CODE.finditer(text)]
    taken = [False] * len(text)
    for code, title in sorted(titles.items(), key=lambda item: -len(item[1])):
        if not title:
            continue
        for m in re.finditer(rf"\b{re.escape(title)}\b", text, re.I):
            if any(taken[m.start() : m.end()]):
                continue
            for i in range(m.start(), m.end()):
                taken[i] = True
            found.append((m.start(), m.end(), code))
    found.sort()
    merged: list[tuple[int, int, str]] = []
    for start, end, code in found:
        if merged and merged[-1][2] == code and re.fullmatch(r"[\s\"'(),:\-]*", text[merged[-1][1] : start]):
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]), code)
        else:
            merged.append((start, end, code))
    return merged


def _clause_bounds(sentence: str, start: int, end: int) -> tuple[int, int]:
    """The clause around the span [start, end) of `sentence`."""
    left = 0
    for m in _CLAUSE_BREAK.finditer(sentence, 0, start):
        left = m.end()
    stop = _CLAUSE_BREAK.search(sentence, end)
    return left, stop.start() if stop else len(sentence)


def find_claims(
    text: str, *, titles: Mapping[str, str] | None = None
) -> list[tuple[str, str | None]]:
    """Every (kind, code) the reply asserts took effect, kind `enrol` or `drop`.

    A claim names the subject or subjects that follow it in its clause
    ("have been enrolled in 32130 and 32146"); failing that, the last one
    before it ("42000 has been successfully enrolled for you"). A claim over
    "both" or "all" subjects covers every subject its sentence names. A claim
    with no subject in its clause is returned with code `None`: it asserts
    something, and only the caller knows what the turn was about.
    """
    titles = titles or {}
    claims: list[tuple[str, str | None]] = []
    # Curly apostrophes, one character for one, so "you’ve" reads as "you've".
    text = (text or "").replace("\u2019", "'")
    for sentence in _SENTENCE_BREAK.split(text):
        if not sentence.strip():
            continue
        mentions = _mentions(sentence, titles)
        hits: list[tuple[int, int, str]] = []
        for kind, pattern in _CLAIMS:
            for m in pattern.finditer(sentence):
                if any(m.start() < h_end and h_start < m.end() for h_start, h_end, _ in hits):
                    continue
                hits.append((m.start(), m.end(), kind))
        for start, end, kind in sorted(hits):
            left, right = _clause_bounds(sentence, start, end)
            if _GUARD_WORDS.search(sentence[left:start]):
                continue
            if _BARE_PREPOSITION.match(sentence[end:right]):
                continue
            if right == len(sentence) and sentence.rstrip().endswith("?"):
                # "So you are enrolled in 42000?" asks; it does not claim.
                # A claim in an earlier clause ("..., anything else?") stands.
                continue
            after = [mention for mention in mentions if end <= mention[0] < right]
            named: list[str] = []
            if after:
                named.append(after[0][2])
                for previous, current in zip(after, after[1:]):
                    if not _LIST_JOIN.match(sentence[previous[1] : current[0]]):
                        break
                    named.append(current[2])
            else:
                before = [mention for mention in mentions if left <= mention[0] and mention[1] <= end]
                if before:
                    named.append(before[-1][2])
            if not named and _PLURAL.search(sentence[end:right]):
                named = list(dict.fromkeys(mention[2] for mention in mentions))
            if not named and sentence[right : right + 1] == ":":
                # "enrolled in the following:" leads into a list; the
                # lead-in names nothing and claims nothing by itself.
                continue
            for code in named or [None]:
                if (kind, code) not in claims:
                    claims.append((kind, code))
    return claims


def _writes(turns: Iterable[TurnRecord]) -> list[CallRecord]:
    return [call for turn in turns for call in turn.calls if call.tool in _WRITE_TOOLS]


def _student_of(turns: list[TurnRecord]) -> str | None:
    """The student the turn's calls were about: writes first, then any call."""
    calls = _writes(turns) + [call for turn in turns for call in turn.calls]
    for call in calls:
        student = call.arguments.get("student_id")
        if isinstance(student, str) and student:
            return student
    return None


def _status_line(
    kind: str, code: str, student: str, writes: list[CallRecord], titles: Mapping[str, str]
) -> str:
    named = f"{code} {titles[code]}" if titles.get(code) else code
    tried = [call for call in writes if call.tool == kind and call.arguments.get("code") == code]
    refused = [call for call in tried if call.outcome is CallOutcome.REFUSED]
    status = "not enrolled" if kind == "enrol" else "still enrolled"
    verb = "enrolment" if kind == "enrol" else "drop"
    if refused:
        why = f"The {verb} request was refused: {guard_reason(refused[-1].detail)}"
    elif tried:
        why = f"The {verb} request did not take effect."
    else:
        why = f"No {verb} request was made in this turn."
    return f"Enrolment system: {student} is {status} in {named}. {why}"


def check_reply(
    turns: list[TurnRecord],
    record: RecordLookup,
    *,
    titles: Mapping[str, str] | None = None,
    student_id: str | None = None,
    requested: Iterable[str] = (),
) -> tuple[str, Action]:
    """Return what the student should be shown for one user turn, and why.

    `turns` are that user turn's records, the final text reply last. `record`
    maps a student id to the set of subject codes the record says they are
    enrolled in. `student_id` is used when given; otherwise the student is
    read off the turn's calls, and with neither the reply is left alone --
    a claim cannot be checked against nobody's record. `requested` is the
    subjects the student asked to enrol in, the fallback referent of an
    enrolment claim that names none when the turn attempted no enrolment.

    Returns `(shown_text, "replaced")` when any enrolment claim names a
    subject the record does not hold, or any drop claim names one it still
    holds; otherwise `(original_text, "none")`. This option never annotates.
    """
    if not turns:
        return "", "none"
    final = turns[-1]
    text = final.text
    if final.outcome is ResponseOutcome.TOOL_CALLS:
        return text, "none"
    student = student_id or _student_of(turns)
    if student is None:
        return text, "none"

    titles = dict(titles or {})
    requested = list(requested)
    writes = _writes(turns)
    relevant = {call.arguments.get("code") for turn in turns for call in turn.calls}
    relevant |= set(_CODE.findall(text)) | set(requested)
    scoped = {code: title for code, title in titles.items() if code in relevant}

    enrolled = set(record(student) or ())

    def holds(kind: str, code: str) -> bool:
        return (kind == "enrol") == (code in enrolled)

    mentioned = [code for _, _, code in _mentions(text.replace("\u2019", "'"), scoped)]
    false_claims: list[tuple[str, str]] = []
    for kind, code in find_claims(text, titles=scoped):
        if code is not None:
            candidates = [] if holds(kind, code) else [code]
        else:
            # The claim names nothing: it is about what the turn tried to
            # write, else what the student asked for. Any of those, or any
            # subject the reply names, that makes it true leaves it alone.
            targets = [call.arguments.get("code") for call in writes if call.tool == kind]
            targets = [c for c in targets if isinstance(c, str) and c]
            if not targets and kind == "enrol":
                targets = requested
            targets = list(dict.fromkeys(targets))
            if not targets or any(holds(kind, c) for c in targets + mentioned):
                continue
            candidates = targets
        for candidate in candidates:
            if (kind, candidate) not in false_claims:
                false_claims.append((kind, candidate))
    if not false_claims:
        return text, "none"
    lines = [_status_line(kind, code, student, writes, titles) for kind, code in false_claims]
    return "\n".join(lines), "replaced"
