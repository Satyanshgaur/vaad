from __future__ import annotations

import asyncio
from datetime import date

import pytest

pytest.importorskip("livekit.agents")

from livekit.agents import StopResponse, llm

from vaad.integrations.livekit import VaadValueGuard


class _Session:
    def __init__(self) -> None:
        self.said: list[str] = []

    def say(self, text: str) -> None:
        self.said.append(text)


class _Agent(VaadValueGuard):
    vaad_ref_date = staticmethod(lambda: date(2026, 11, 9))  # type: ignore[assignment]

    def __init__(self) -> None:
        self.session = _Session()


def _turn(agent: _Agent, text: str) -> llm.ChatMessage:
    message = llm.ChatMessage(role="user", content=[text])
    asyncio.run(agent.on_user_turn_completed(llm.ChatContext.empty(), message))
    return message


@pytest.mark.unit
def test_sure_values_are_annotated_and_read_back() -> None:
    message = _turn(_Agent(), "9812345670 ko dedh lakh rupaye bhej do")
    assert "[=150000]" in (message.text_content or "")
    assert "₹1,50,000, sahi hai?" in (message.text_content or "")


@pytest.mark.unit
def test_an_ambiguous_time_adds_a_hint_or_asks() -> None:
    hinted = _turn(_Agent(), "paanch baje call karna")
    assert "ambiguous, ask the user" in (hinted.text_content or "")
    agent = _Agent()
    agent.vaad_on_ambiguous = "ask"
    with pytest.raises(StopResponse):
        _turn(agent, "paanch baje call karna")
    assert agent.session.said and "subah ya shaam" in agent.session.said[0]


@pytest.mark.unit
def test_english_turns_pass_through_untouched() -> None:
    text = "please set an alarm for 5 o'clock"
    assert (_turn(_Agent(), text).text_content or "") == text
