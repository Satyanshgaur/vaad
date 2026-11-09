"""The value guard: what a voice or chat agent should do with each value in a user's turn.

``inspect_turn`` finds amounts, clock times, dates, durations, quantities and phone numbers
in Hindi/Hinglish text and sorts each into *sure* (safe to use) or *ask* (the text is ambiguous:
no AM/PM, an unmarked "kal", several numbers and no currency word). It never invents a value.
For a sure value of high consequence (an amount, a phone number) ``readback`` gives the
confirmation line to speak before acting.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from vaad.canon import annotate_turn
from vaad.canon.dates import find_dates
from vaad.canon.money import find_amounts
from vaad.canon.numbers import find_numbers
from vaad.canon.phones import parse_phone
from vaad.canon.times import find_durations, find_times
from vaad.canon.units import find_quantities

SURE = 0.9
_HIGH_CONSEQUENCE = frozenset({"amount", "phone", "number"})
_BARE_MIN = 100  # a spoken number below this is rarely the value that matters


@dataclass(frozen=True, slots=True)
class Finding:
    kind: str  # amount | time | date | duration | quantity | phone | number (no unit or currency)
    text: str  # the words in the turn (the caller's own text; do not log it if it is private)
    start: int
    end: int
    value: object
    confidence: float
    reason: str

    @property
    def status(self) -> str:
        return "sure" if self.confidence >= SURE else "ask"


@dataclass(frozen=True, slots=True)
class TurnReport:
    annotated: str
    findings: list[Finding] = field(default_factory=list)

    @property
    def ask(self) -> list[Finding]:
        return [f for f in self.findings if f.status == "ask" and f.kind in _ASKABLE]

    @property
    def confirm(self) -> list[Finding]:
        return [f for f in self.findings if f.status == "sure" and f.kind in _HIGH_CONSEQUENCE]

    @property
    def question(self) -> str | None:
        return " ".join(clarify(f) for f in self.ask) or None


_ASKABLE = frozenset({"amount", "time", "date"})


def format_inr(value: int | float) -> str:
    """Indian digit grouping: 150000 -> 1,50,000."""
    whole = int(value)
    digits = str(abs(whole))
    if len(digits) > 3:
        head, tail = digits[:-3], digits[-3:]
        parts: list[str] = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        digits = ",".join([*parts, tail])
    frac = f"{value - whole:.2f}"[1:] if value != whole else ""
    return ("-" if whole < 0 else "") + digits + frac


def readback(f: Finding) -> str:
    """The confirmation line (Hinglish) for a sure, high-consequence value."""
    if f.kind == "number":
        return f"{format_inr(f.value)}, sahi hai?"  # type: ignore[arg-type]
    if f.kind == "amount":
        return f"₹{format_inr(f.value)}, sahi hai?"  # type: ignore[arg-type]
    if f.kind == "phone":
        digits = str(f.value)
        return f"Number {' '.join(digits)}, sahi hai?"
    return f"{f.value}, sahi hai?"


def clarify(f: Finding) -> str:
    """The question (Hinglish) for an ambiguous value; it names the words, never the guess."""
    if f.kind == "time":
        return f"'{f.text}': subah ya shaam? Kripya batayein."
    if f.kind == "date":
        return f"'{f.text}': kaun si tarikh? Kripya din ya tarikh batayein."
    return f"'{f.text}': kitni rakam? Kripya ek baar saaf batayein."


def inspect_turn(text: str, ref_date: date) -> TurnReport:
    found: list[Finding] = []
    for t in find_times(text):
        found.append(
            Finding("time", text[t.start : t.end], t.start, t.end, t.value, t.confidence, t.reason)
        )
    for d in find_dates(text, ref_date):
        found.append(
            Finding("date", text[d.start : d.end], d.start, d.end, d.value, d.confidence, d.reason)
        )
    for m in find_durations(text):
        found.append(
            Finding(
                "duration", text[m.start : m.end], m.start, m.end, m.minutes, m.confidence, m.reason
            )
        )
    for q in find_quantities(text):
        found.append(
            Finding(
                "quantity",
                text[q.start : q.end],
                q.start,
                q.end,
                f"{q.value} {q.unit}",
                q.confidence,
                "quantity",
            )
        )
    for a in find_amounts(text):
        s = a.source
        if s is not None:
            found.append(
                Finding(
                    "amount", text[s.start : s.end], s.start, s.end, a.value, a.confidence, a.reason
                )
            )
    phone = parse_phone(text)
    if phone is not None and phone.source is not None:
        s = phone.source
        found.append(
            Finding(
                "phone",
                text[s.start : s.end],
                s.start,
                s.end,
                phone.value,
                phone.confidence,
                phone.reason,
            )
        )
    for n in find_numbers(text):  # "dedh hazaar" with no rupaye: still a value worth reading back
        covered = any(f.start < n.end and n.start < f.end for f in found)
        span = text[n.start : n.end]
        if covered or n.confidence < SURE or span.strip().isdigit() or float(n.value) < _BARE_MIN:
            continue
        found.append(Finding("number", span, n.start, n.end, n.value, n.confidence, n.reason))
    found.sort(key=lambda f: (f.start, f.end))
    return TurnReport(annotate_turn(text, ref_date), found)
