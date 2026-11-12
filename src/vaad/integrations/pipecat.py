"""A Pipecat processor that grounds Hindi/Hinglish spoken values between STT and the LLM.

    pipeline = Pipeline([transport.input(), stt, VaadValueGuard(), llm, tts, transport.output()])

It works on the transcript text, so it is independent of the STT vendor. Install with
``pip install vaad[pipecat]``. Text only so far; behaviour on real ASR output is untested.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date

from pipecat.frames.frames import Frame, TranscriptionFrame, TTSSpeakFrame
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor

from vaad.guard import inspect_turn, readback
from vaad.router.langid import detect
from vaad.types import Lang


class VaadValueGuard(FrameProcessor):
    """Rewrite each final transcript with the parsed values; deal with ambiguity.

    ``on_ambiguous``: ``"hint"`` (default) appends a note so the LLM asks; ``"ask"`` speaks the
    clarifying question itself and holds the transcript back. ``confirm_high_value`` appends a
    read-back note for sure amounts and phone numbers so the LLM confirms before acting.
    English turns pass through untouched unless ``skip_english=False``.
    """

    def __init__(
        self,
        ref_date: Callable[[], date] = date.today,
        on_ambiguous: str = "hint",
        confirm_high_value: bool = True,
        skip_english: bool = True,
        **kwargs: object,
    ) -> None:
        super().__init__(**kwargs)  # type: ignore[arg-type]
        if on_ambiguous not in ("hint", "ask"):
            raise ValueError("on_ambiguous must be 'hint' or 'ask'")
        self._ref_date = ref_date
        self._on_ambiguous = on_ambiguous
        self._confirm = confirm_high_value
        self._skip_english = skip_english

    async def process_frame(self, frame: Frame, direction: FrameDirection) -> None:
        await super().process_frame(frame, direction)
        if not isinstance(frame, TranscriptionFrame):
            await self.push_frame(frame, direction)
            return
        if self._skip_english and detect(frame.text).lang is Lang.EN:
            await self.push_frame(frame, direction)
            return
        report = inspect_turn(frame.text, self._ref_date())
        if report.ask and self._on_ambiguous == "ask":
            await self.push_frame(TTSSpeakFrame(report.question or ""), direction)
            return
        text = report.annotated
        if report.ask:
            text += f" [vaad: ambiguous, ask the user: {report.question}]"
        if self._confirm and report.confirm:
            text += (
                " [vaad: confirm before acting: "
                + "; ".join(readback(f) for f in report.confirm)
                + "]"
            )
        frame.text = text
        await self.push_frame(frame, direction)
