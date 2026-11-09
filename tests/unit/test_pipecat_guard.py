import asyncio
from datetime import date

import pytest

pytest.importorskip("pipecat")

from pipecat.frames.frames import TranscriptionFrame, TTSSpeakFrame
from pipecat.processors.frame_processor import FrameDirection

from vaad.integrations.pipecat import VaadValueGuard


async def _run(guard: VaadValueGuard, text: str) -> list[object]:
    pushed: list[object] = []

    async def capture(frame: object, direction: object = None, *a: object, **k: object) -> None:
        pushed.append(frame)

    guard.push_frame = capture  # type: ignore[method-assign]
    frame = TranscriptionFrame(text=text, user_id="u", timestamp="0")
    await guard.process_frame(frame, FrameDirection.DOWNSTREAM)
    return pushed


@pytest.mark.unit
def test_a_sure_amount_is_annotated_and_confirmed() -> None:
    guard = VaadValueGuard(ref_date=lambda: date(2026, 11, 9))
    out = asyncio.run(_run(guard, "dedh lakh rupaye bhej do"))
    text = out[-1].text  # type: ignore[attr-defined]
    assert "[=150000]" in text and "1,50,000" in text


@pytest.mark.unit
def test_an_ambiguous_time_is_held_back_and_asked_in_ask_mode() -> None:
    guard = VaadValueGuard(ref_date=lambda: date(2026, 11, 9), on_ambiguous="ask")
    out = asyncio.run(_run(guard, "saade aath baje aana"))
    assert len(out) == 1 and isinstance(out[0], TTSSpeakFrame)
