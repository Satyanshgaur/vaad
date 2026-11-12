from __future__ import annotations

from datetime import date

import pytest

from vaad.canon import annotate_turn, check_argument, field_kind

REF = date(2026, 10, 24)
WEIGHT = {"type": "number", "description": "Parcel weight in kilograms"}
AMOUNT = {"type": "number", "description": "Amount in rupees"}
DELIVERY = {"type": "string", "description": "Delivery date, YYYY-MM-DD"}
STATEMENT_END = {"type": "string", "description": "End of the bank statement period, YYYY-MM-DD"}
PHONE = {"type": "string", "description": "10-digit Indian mobile number"}


@pytest.mark.unit
@pytest.mark.parametrize(
    ("name", "schema", "kind"),
    [
        ("weight_kg", WEIGHT, "quantity"),
        ("amount_inr", AMOUNT, "money"),
        ("delivery_date", DELIVERY, "date"),
        ("recipient_phone", PHONE, "phone"),
        ("time", {"type": "string", "description": "24-hour HH:MM"}, "time"),
        ("note", {"type": "string", "description": "Free text"}, "other"),
        ("city", {"type": "string"}, "other"),
        ("tenure_months", {"type": "integer"}, "other"),
    ],
)
def test_field_kind(name: str, schema: dict[str, object], kind: str) -> None:
    assert field_kind(name, schema) == kind


@pytest.mark.unit
def test_agree_repair_and_ungrounded() -> None:
    assert check_argument("weight_kg", WEIGHT, 1.5, "dedh kilo cheeni", REF).status == "agree"  # type: ignore[union-attr]
    repair = check_argument("weight_kg", WEIGHT, 15, "dedh kilo cheeni", REF)
    assert repair is not None and repair.status == "repair" and repair.value == 1.5
    assert repair.confidence >= 0.9
    none = check_argument("weight_kg", WEIGHT, 3, "order bhej do", REF)
    assert none is not None and none.status == "ungrounded"
    assert check_argument("note", {"type": "string"}, "x", "dedh kilo", REF) is None


@pytest.mark.unit
def test_money_and_phone_repairs() -> None:
    amount = check_argument("amount_inr", AMOUNT, 1.5, "dedh lakh rupaye bhejo", REF)
    assert amount is not None and amount.value == 150000 and amount.status == "repair"
    phone = check_argument("recipient_phone", PHONE, "981234567", "98123 45670 pe bhejo", REF)
    assert phone is not None and phone.value == "9812345670" and phone.status == "repair"


@pytest.mark.unit
def test_kal_direction_comes_from_the_tense_or_the_field() -> None:
    ok = check_argument("delivery_date", DELIVERY, "2026-10-25", "kal tak bhej do", REF)
    assert ok is not None and ok.status == "agree"
    fix = check_argument("delivery_date", DELIVERY, "2026-10-23", "kal tak bhej do", REF)
    assert fix is not None and fix.status == "repair" and fix.value == "2026-10-25"
    past = check_argument("to_date", STATEMENT_END, "2026-10-23", "1 October se kal tak", REF)
    assert past is not None and past.status == "agree"  # the field says statement: past


@pytest.mark.unit
def test_agreeing_with_an_ambiguous_reading_is_still_ambiguous() -> None:
    bare = {"type": "string", "description": "Date, YYYY-MM-DD"}
    got = check_argument("date", bare, "2026-10-25", "kal", REF)
    assert got is not None and got.status == "ambiguous" and got.confidence < 0.6
    time = check_argument(
        "time", {"type": "string", "description": "24-hour HH:MM"}, "17:00", "paanch baje", REF
    )
    assert time is not None and time.status == "ambiguous"


@pytest.mark.unit
def test_annotate_turn_marks_only_spoken_forms() -> None:
    out = annotate_turn(
        "dedh kilo cheeni, kal tak bhej do, saade nau baje subah, 2 kilo, 500 rupaye", REF
    )
    assert "dedh [=1.5] kilo" in out and "[=09:30]" in out and "[=2026-10-25]" in out
    assert "2 kilo," in out and "[=2]" not in out and "[=500]" not in out
    assert annotate_turn("hello", REF) == "hello"
    assert "[=" not in annotate_turn("kal tak", REF)  # no tense cue: not sure enough to annotate


@pytest.mark.unit
def test_phone_numbers_are_masked_in_the_audit_helper() -> None:
    from vaad.server.pipeline import _mask

    assert _mask("9812345670") == "XXXXXXXX70"


@pytest.mark.unit
def test_canon_version_changes_with_the_lexicons() -> None:
    from vaad import __version__
    from vaad.canon.version import canon_version

    assert canon_version().startswith(__version__ + "+lex.")


@pytest.mark.unit
def test_annotate_leaves_plain_english_and_stated_anchors_alone() -> None:
    assert annotate_turn("remind me to stretch at 6 pm", REF) == "remind me to stretch at 6 pm"
    assert annotate_turn("any trains to Pune today?", REF) == "any trains to Pune today?"
    stated = "rain forecast for tomorrow? today is Friday March 3rd 2023"
    assert "[=2026" not in annotate_turn(stated, REF)  # our reference date would contradict theirs
    assert "[=2026-10-25]" in annotate_turn("kal subah bhej do", REF)


@pytest.mark.unit
def test_a_year_we_assumed_is_not_repaired_over_the_models() -> None:
    got = check_argument("date", DELIVERY, "2023-04-03", "send it on April 3rd", REF)
    assert got is not None and got.status == "agree"
    wrong = check_argument("date", DELIVERY, "2026-05-03", "send it on April 3rd", REF)
    assert wrong is not None and wrong.status == "repair"  # a different day is still repaired


@pytest.mark.unit
def test_english_dates_with_of_and_a_trailing_year() -> None:
    from vaad.canon.dates import find_dates

    of = find_dates("the show is on the 9th of June 2024", REF)
    assert [(d.value, d.confidence) for d in of] == [("2024-06-09", 0.95)]
    trailing = find_dates("from May 2nd to May 4th 2025", REF)
    assert trailing[-1].value == "2025-05-04" and trailing[-1].confidence == 0.95


@pytest.mark.unit
def test_an_obligation_with_the_infinitive_points_to_the_future() -> None:
    from vaad.canon.dates import find_dates

    found = find_dates("EMI parso tak bharni hai", REF)
    assert found and found[0].value == "2026-10-26" and found[0].confidence >= 0.9


@pytest.mark.unit
def test_a_bare_spoken_amount_supports_the_models_value_but_never_repairs_it() -> None:
    same = check_argument("amount_inr", AMOUNT, 1500, "9812345670 ko dedh hazaar bhej do", REF)
    assert same is not None and same.status == "agree"
    other = check_argument("amount_inr", AMOUNT, 150, "9812345670 ko dedh hazaar bhej do", REF)
    assert other is not None and other.status == "ungrounded"  # unmarked: we do not overwrite


@pytest.mark.unit
def test_a_field_that_takes_several_units_does_not_force_one() -> None:
    many = {
        "type": "number",
        "description": "Use kg for solids, litre for liquids, piece for items",
    }
    got = check_argument("quantity", many, 2, "do kilo cheeni bhej do", REF)
    assert got is not None and got.status == "agree"
