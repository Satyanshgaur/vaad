# Positioning (2026-11-09)

## The one-line position

**vaad is the value guard between speech-to-text and your tools for Hindi/Hinglish agents: it never lets a
wrong amount, time or date execute silently. It is sure, or it asks.** Open source, deterministic, ASR-agnostic,
with an audit trail.

Not "Hinglish tool calling for small models" (too broad, and H1 showed natural Hinglish is not the problem), and
not "a normalizer" (a commodity word). The thing a buyer pays to avoid is a **wrong-value execution**: a wrong
payment amount, a missed appointment, a wrong delivery date.

## Why this framing is stronger

| Claim | Evidence we hold |
|---|---|
| Wrong values are common without a guard | Test split, wrong-value rate off -> both: Granite 33.2 -> 19.2%, Ministral 27.5 -> 13.0%, Qwen 18.0 -> 13.8%. Value-heavy Hinglish pass^4 +37 to +59 points (RESULTS R21). |
| It knows when it is not sure | Outputs at confidence >= 0.9 right 97-100%; ambiguous AM/PM and unmarked "kal" are asked, not guessed (CALIBRATION.md). |
| It is auditable | Per-argument trail: span, rule, confidence, lexicon fingerprint, no user text (ARCHITECTURE.md). |
| It does not depend on one ASR | It works on text; `VaadValueGuard` for Pipecat sits after any STT. |

## Market signals (secondary sources; verify before quoting)

- Voice-agent builders report Hindi numbers not captured correctly
  ([Retell community thread](https://community.retellai.com/t/problem-with-stt/2713)).
- A banking-voice vendor describes "eight thousand" heard as "eighteen hundred" as a payment-logging error
  ([Caller.digital](https://caller.digital/blog/india-voice-ai-accuracy-global-models-fail-indian-languages)).
- Normalization changes can arrive silently with an ASR vendor update or configuration drift
  ([Hamming](https://hamming.ai/blog/7-voice-agent-asr-failure-modes-in-production)); the same spoken number can
  come out as a word or a digit depending on mode
  ([Sarvam](https://www.sarvam.ai/blogs/evaluating-indian-language-asr)). A guard that is independent of the
  ASR vendor is the stable layer.
- Indian voice-agent platforms are funded and competing on reliability (Bolna's seed was $6.3M,
  [YourStory](https://yourstory.com/ai-story/voice-ai-startup-bolna-raises-63m-led-by-general-catalyst)); they are both
  possible partners and possible competitors.

## Who it is for, in order

1. **Builders of Hindi voice/chat agents on Pipecat or LiveKit** (self-serve, open source). They hit this problem
   first and can adopt a plugin in an afternoon. Install: `pip install "vaad[pipecat]"` or `"vaad[livekit]"`.
2. **Teams where a wrong value costs money**: collections and payment reminders, e-commerce and logistics
   (COD amount, delivery date), appointment booking. They buy the read-back line and the audit trail.
3. **Platforms** as an integration partner or an evaluation of their own pipeline.

## What ships now

`inspect_turn` (what to use, confirm or ask), `readback` (the Hinglish confirmation line with Indian digit
grouping), `vaad guard "<text>"`, the Pipecat processor `vaad.integrations.pipecat.VaadValueGuard`, the LiveKit mixin `vaad.integrations.livekit.VaadValueGuard`
(`hint` or `ask` mode), the gateway, the parsers, and the benchmark numbers above.

## What we cannot yet say

- **ASR output is untested** (v2, needs audio). We say "works on the transcript text".
- **Larger models are untested.** If a hosted 70B model has no spoken-value gap, the market is small or on-prem
  models and non-LLM pipelines; we must measure it.
- **English cost:** `annotate` costs nothing detectable in English (fresh set, pooled -0.4 [-2.2, +1.1], R23). `both`
  costs about 2 points (pooled -2.2 [-4.2, -0.4]), mostly from the guard asking on English times and dates. A language
  gate is the fix and is not built; until then the guard is "free to add" only in `annotate` mode.
- No customer has used it. The first proof is a design partner's before/after.

## Next 30 days (no recordings needed)

1. Build the language gate for verify/ask and test it on a new fresh English sample (diagnosis done, R22-R23).
   **Done** (R25: -1.0 [-2.2, +0.0], within tolerance).
2. Measure one 7-9B local model for the "do bigger models need it?" question. **Done** (R25: the 9B has the same gap).
3. A visible demo: a Hindi payment where the unguarded agent wires the wrong amount and the guarded one confirms.
   **Partly:** `examples/demo_payment.py` compares the bare model with the guard's output; an end-to-end run is still to do.
4. Offer the Pipecat plugin to three Indian voice-agent builders for a measured before/after. **Not started.**
5. Reviewer pass on the lexicons (REVIEWER_NEEDS R3) so the claim "native-reviewed" becomes true. **Not started.**

Superseded by the 2026-12-26 plan in PLAN.md (audio first, with the dual-transcript cross-check as the voice pitch:
"vaad turns your ASR's number formatting into a second opinion, and asks when the two disagree").

## Pricing stance

The library stays free (Apache-2.0). Revenue, if any, comes later from domain lexicon packs (BFSI, logistics),
managed evaluation of a team's own transcripts, and integration support.
