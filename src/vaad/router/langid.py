"""Deterministic language ID: script check plus a Hinglish marker-word score.

Devanagari -> hi. Roman text with at least one Hinglish marker word -> hinglish. Otherwise en.
The marker list is short and AI-written (not native-reviewed): words that are Hindi and not
English, so an English sentence is not mistaken for Hinglish. It is used to leave English turns
alone, where asking "subah ya shaam?" costs accuracy and helps no one.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from vaad.types import Lang

_DEVANAGARI = re.compile(r"[ऀ-ॿ]")
_WORD = re.compile(r"[a-z]+")
_MARKER_TEXT = (
    "hai hain hoga hogi honge tha thi kar karo karna kijiye kardo bhej bhejo bhejna mujhe mera "
    "meri mere hum humein aap aapka tum nahi nahin kya kyun kaise kab kal parso aaj abhi baje "
    "subah shaam dopahar raat rupaye rupaya rupay lakh crore hazaar hazar dedh dhai sava saade "
    "paune adhai tak mein liye chahiye batao bata dikhao laga lagao dena dedo lena leke wala wali "
    "aur lekin toh ka ki ke ko pe se do de mangwa mangwao mangao dijiye dijie bhi sirf zaroor ji "
    "haan ek teen paanch saat aath nau das "
)
_MARKERS = frozenset(_MARKER_TEXT.split())
# Words below also occur in English text ("do"), in Indian English ("crore") or are short
# particles; they count only with a second marker.
_WEAK = frozenset(
    {"ek", "teen", "das", "aur", "toh", "ji", "bhi", "tak", "kar", "wala", "wali", "lakh", "crore",
     "se", "do", "de", "pe", "ka", "ki", "ke", "ko"}
)  # fmt: skip
_STRONG = _MARKERS - _WEAK


@dataclass(frozen=True, slots=True)
class LangResult:
    lang: Lang
    confidence: float


def detect(text: str) -> LangResult:
    """Classify a user turn as en, hi (Devanagari) or hinglish (Romanized). Well under 1 ms."""
    if _DEVANAGARI.search(text):
        return LangResult(Lang.HI, 0.99)
    words = _WORD.findall(text.lower())
    strong = sum(w in _STRONG for w in words)
    weak = sum(w in _WEAK for w in words)
    if strong >= 1 or weak >= 2:
        return LangResult(Lang.HINGLISH, min(0.99, 0.7 + 0.1 * (strong + weak)))
    return LangResult(Lang.EN, 0.9 if len(words) >= 3 else 0.6)
