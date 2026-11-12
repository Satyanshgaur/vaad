from __future__ import annotations

import pytest

from vaad.router.langid import detect
from vaad.types import Lang


@pytest.mark.unit
@pytest.mark.parametrize(
    ("text", "lang"),
    [
        ("kal subah saade nau baje reminder laga do", Lang.HINGLISH),
        ("9876501234 pe paanch sau rupaye bhej do", Lang.HINGLISH),
        ("मुझे कल सुबह उठा देना", Lang.HI),
        ("what is the weather in Paris tomorrow", Lang.EN),
        ("add a reminder to call mom at 5 pm", Lang.EN),
        ("do you know a good place to eat", Lang.EN),
    ],
)
def test_detect(text: str, lang: Lang) -> None:
    assert detect(text).lang is lang


@pytest.mark.unit
def test_a_single_weak_word_is_not_hinglish() -> None:
    assert detect("ek ticket please").lang is Lang.EN
    assert detect("ek teen ticket please").lang is Lang.HINGLISH
