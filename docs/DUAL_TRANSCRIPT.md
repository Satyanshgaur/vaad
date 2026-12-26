# Dual-transcript cross-check (design, 2026-12-26)

**Status: planned, not built, not measured.** This is the design for the voice version of the guard. It is tested
as part of the audio work (AUDIO_SPEC.md) and pre-registered in PREREG.md before any run.

## The problem it solves

Several ASR engines now convert spoken numbers to digits themselves (inverse text normalization, ITN). That moves
the spoken-value error from the LLM into the ASR, where it is harder to see: if "dedh hazaar" comes out of the ASR
as `1000`, the text that reaches the LLM is a clean digit and nothing downstream can tell it is wrong. Neither output
mode is safe on its own:

| ASR output mode | What reaches the agent | Failure |
|---|---|---|
| verbatim (words kept) | "dedh hazaar rupaye" | The LLM must convert the words; small models get it wrong (RESULTS R11, H1b). vaad's parsers handle this today. |
| normalized (digits) | "1000 rupaye" | A wrong conversion looks authoritative. No signal of doubt. |

## The idea

Get **both** renderings of the same utterance and compare the values they imply:

1. The verbatim transcript goes through vaad's parsers: value, span, confidence, reason (as today).
2. The normalized transcript's numerals, times and dates are read as the ASR's own values.
3. The two are aligned by kind and position (amount with amount, time with time) and compared.

| Outcome | Action |
|---|---|
| **agree** | Two independent derivations give the same value. Use it, and check the tool argument against it (verify). |
| **disagree** | Ask, naming the reading vaad trusts more ("₹1,500, sahi hai?"), and log both values in the audit trail. |
| **only one side has a value** | Fall back to today's behaviour: the parser's confidence decides use, confirm or ask. |

Disagreement acts as a doubt signal that neither single transcript has, much like checking whether several samples
from one model agree.

## What it cannot catch

Both modes come from the same acoustic model. If the audio itself was misheard ("dhai" heard for "dedh"), both
transcripts agree on the wrong value. The cross-check catches **normalization** errors, not **recognition** errors.
Recognition errors still rely on the read-back ("₹2,500, sahi hai?"), which is why the guard keeps confirming
high-value amounts even when both sides agree. A second, independent ASR in place of a second mode would catch some
recognition errors too, at more cost; that is a variant to measure, not the default.

## Ways to get two renderings

- One engine, two modes, two requests in parallel. Sarvam documents a transcribe mode (digits) and a verbatim mode
  (words); its docs disagree on how saaras:v3 behaves, and saaras:v4 is now the recommended model, so behaviour is
  checked by experiment, not taken from the docs.
- One verbatim open model (e.g. IndicConformer, Whisper) plus an open ITN (Vakyansh/indic-punct) on its output.
- Two different engines (one verbatim, one normalized).

Which other vendors expose a words-versus-digits switch is to be checked per vendor before claiming support.

Cost: roughly twice the STT spend when two requests are needed. The two requests run in parallel, so added latency is
the slower of the two plus vaad's comparison (parsers run in well under 1 ms at p50, RESULTS R21).

## Planned interface (not built)

```python
from vaad.guard import cross_check  # planned

cross_check(
    verbatim="kal dedh hazaar bhej do", normalized="kal 1000 bhej do", ref_date=date(2026, 12, 26)
)
# [CrossFinding(kind="amount", verbatim_value=1500, normalized_value=1000, status="disagree",
#               action="ask", say="₹1,500, sahi hai?")]
```

The Pipecat processor and the LiveKit mixin would accept an optional second transcript; with only one, they behave
exactly as today.

## How it will be measured (draft; pre-register before running)

On each recorded utterance (AUDIO_SPEC.md), per ASR system:

- normalized-mode value correct; verbatim-transcript parse correct;
- agreement rate, and **accuracy when the two agree**;
- **catch rate:** the share of wrong normalized values that the cross-check turns into a question;
- extra-ask rate: questions asked where the normalized value was already right;
- final tool-call correctness and wrong-value rate with and without the cross-check.

Draft adoption rule (to be fixed in PREREG.md before data exists): adopt as the default voice mode if accuracy when
the two agree is at least 99%, the catch rate is at least 50%, and extra asks stay at or below 10% of utterances.

A first look needs no recordings: run an open ITN over verbatim reference transcripts mined from IndicVoices or
Kathbath (OPEN_DATA.md) and count where it disagrees with vaad's parse. That measures disagreement, not who is right,
so it is a scoping step, not evidence.
