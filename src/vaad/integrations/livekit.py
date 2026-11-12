"""A LiveKit Agents mixin that grounds Hindi/Hinglish spoken values before the LLM replies.

    class Assistant(VaadValueGuard, Agent): ...

It edits the finished user turn, so it is independent of the STT plugin. Install with
``pip install vaad[livekit]``. Text only so far; behaviour on real ASR output is untested.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from typing import Any

from livekit.agents import StopResponse, llm

from vaad.guard import inspect_turn, readback
from vaad.router.langid import detect
from vaad.types import Lang


class VaadValueGuard:
    """Put before ``Agent`` in the bases. Set ``vaad_*`` class attributes to change behaviour.

    ``vaad_on_ambiguous``: ``"hint"`` appends a note so the LLM asks; ``"ask"`` speaks the
    clarifying question itself and stops the reply. ``vaad_confirm_high_value`` adds a read-back
    note for sure amounts and phone numbers so the LLM confirms before acting.
    """

    vaad_on_ambiguous: str = "hint"
    vaad_confirm_high_value: bool = True
    vaad_skip_english: bool = True  # English turns pass through untouched
    vaad_ref_date: Callable[[], date] = staticmethod(date.today)  # type: ignore[assignment]

    async def on_user_turn_completed(
        self, turn_ctx: llm.ChatContext, new_message: llm.ChatMessage
    ) -> None:
        text_in = new_message.text_content or ""
        if self.vaad_skip_english and detect(text_in).lang is Lang.EN:
            return
        report = inspect_turn(text_in, self.vaad_ref_date())
        if report.ask and self.vaad_on_ambiguous == "ask":
            session: Any = self.session  # type: ignore[attr-defined]
            session.say(report.question or "")
            raise StopResponse()
        text = report.annotated
        if report.ask:
            text += f" [vaad: ambiguous, ask the user: {report.question}]"
        if self.vaad_confirm_high_value and report.confirm:
            text += (
                " [vaad: confirm before acting: "
                + "; ".join(readback(f) for f in report.confirm)
                + "]"
            )
        new_message.content = [text]
