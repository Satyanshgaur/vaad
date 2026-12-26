# Changelog

All notable changes to this project are documented here. Versions follow SemVer.

## [Unreleased]

### Changed
- Development is back on GitHub (https://github.com/Satyanshgaur/vaad), which is fully restored; the Codeberg move (2026-11-15) is reverted. Clone URLs in `docs/REPRODUCE.md` and `kaggle/run.py` and the private-split repo in `scripts/private_sync.sh` point to GitHub again, and the `.github/workflows/` CI runs on every PR.
- `.gitignore` keeps per-trial outputs of the test-split (`p4-*`) and held-out human-typed (`h10-*`) runs (`results.jsonl`, `gateway-trace.jsonl`) out of the public repo; their `summary.json` stays committed.

### Added
- `CITATION.cff`.
- `docs/DUAL_TRANSCRIPT.md`: design for the voice guard, comparing the ASR's verbatim and digit transcripts and asking when they disagree (planned, not built). PLAN, PRODUCT, POSITIONING, AUDIO_SPEC and DECISIONS updated with the 2026-12-26 plan.

## [1.1.0] - 2026-11-13

Language gate result (RESULTS R25): on a fresh English sample the gated `both` mode costs -1.0 [-2.2, +0.0] pass^4 points,
inside the pre-registered tolerance; the Hinglish gain is kept. A 9B model has the same spoken-value gap as the 4B (dev).

### Fixed (verifier)
- A bare spoken amount with no currency word ("dedh hazaar", "299 ka recharge") now supports the model's value instead of leaving it unverified; it is never used to repair.
- A field whose description names several units ("kg for solids, litre for liquids") no longer forces one unit on the check.

### Added
- Language gate: verify (and the Pipecat/LiveKit guards) skip English turns by default (`canon.verify_english: false`).
  `vaad.router.langid.detect`: Devanagari, Hinglish marker words, or English; 187/188 dev, 245/251 test.
- Future-tense cues for obligations ("bharni hai", "dena hai", "lena hai"): fewer needless "kaun si tarikh?".

Fresh English check (RESULTS R23): `annotate` pooled -0.4 [-2.2, +1.1] (met); `both` -2.2 [-4.2, -0.4] (not met).

### Fixed
- `annotate` no longer writes into plain English ("today", "9 pm") or contradicts a date the turn states.
- The verifier no longer overwrites the model's year when the turn names none.
- "20th of July 2023" and "April 5th 2023" parse as full dates.

### Added
- LiveKit Agents mixin `vaad.integrations.livekit.VaadValueGuard` (`pip install "vaad[livekit]"`), tested against livekit-agents 1.8.
- The guard reads back bare spoken numbers of 100 or more ("dedh hazaar" -> "1,500, sahi hai?").
- `examples/demo_payment.py`: with and without the guard, live against a local model.

## [1.0.0] - 2026-11-05

First release: see docs/RELEASE_NOTES.md. Text only; audio is planned for v2.

### Added
- `vaad parse "<text>"`: every value found, with confidence and reason; `vaad gaps`: lexicon gap miner.
- Audit trail (`canon_args`, `canon_version`), calibration card, `canon.mode` off/annotate/verify/both.
- Phase 2: `canon` times, dates, durations (tense- and field-aware "kal"), evaluated on MASSIVE hi-IN.
- Open-data survey, prevalence counts and the collection protocol (docs/OPEN_DATA.md, DATA_COLLECTION.md).
- Phase 0: BFCL-Hi/BFCL paired tasks, 140 Hinglish rewrites, the 50-scenario value-heavy set
  (native-reviewed except 51 test rewrites), frozen dev/test split, G0 baseline and compression grid.
- Phase 1: OpenAI-compatible proxy (byte-faithful passthrough when off), JSONL tracing, schema
  tightening, post-generation validation, one guided retry, `vaad_flag` clarification, gates 7 and 9.
- Docs: results log, methods, data sheet, architecture, decision log, reproduction guide, paper notes.
- Project scaffold: package layout, typed stage interfaces, example config.
- Harness: task schema, pass@k / pass^k, bootstrap 95% intervals, deterministic dev/test split
  with lock file, BFCL-style call scorer, leakage guard (gate 10).
- CI with gates 1, 2, 3 and 10.
