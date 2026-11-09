from datetime import date

import pytest

from vaad.guard import format_inr, inspect_turn, readback

REF = date(2026, 11, 9)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("value", "text"),
    [(150000, "1,50,000"), (1500, "1,500"), (999, "999"), (10000000, "1,00,00,000")],
)
def test_indian_grouping(value: int, text: str) -> None:
    assert format_inr(value) == text


@pytest.mark.unit
def test_a_sure_amount_is_confirmed_not_asked() -> None:
    r = inspect_turn("dedh lakh rupaye bhej do", REF)
    assert r.question is None
    assert [readback(f) for f in r.confirm] == ["₹1,50,000, sahi hai?"]


@pytest.mark.unit
def test_a_time_without_part_of_day_is_asked_and_never_guessed() -> None:
    r = inspect_turn("saade aath baje aana", REF)
    assert r.question is not None and "subah ya shaam" in r.question
    assert not r.confirm


@pytest.mark.unit
def test_text_without_values_has_nothing_to_do() -> None:
    r = inspect_turn("namaste, kaise ho aap", REF)
    assert r.findings == [] and r.question is None and r.annotated == "namaste, kaise ho aap"


@pytest.mark.unit
def test_a_bare_spoken_number_is_read_back_but_small_ones_and_quantities_are_not() -> None:
    report = inspect_turn("9812345670 ko dedh hazaar bhej do", REF)
    assert [readback(f) for f in report.confirm if f.kind == "number"] == ["1,500, sahi hai?"]
    assert not [
        f for f in inspect_turn("teen cheezein chahiye", REF).findings if f.kind == "number"
    ]
    assert not [f for f in inspect_turn("dedh kilo cheeni", REF).findings if f.kind == "number"]
