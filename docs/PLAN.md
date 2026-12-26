# vaad: execution plan

This is the working plan, built from [brief.md](brief.md). The brief explains the *why*. This
file lists *what to do each week* and *how each gate is checked*. Tick boxes as work lands, and
add measured numbers (timings, baseline, launch target) where marked.

Budget: about 8 weeks part-time, about 130 hours. A missed gate moves every later date. It is
never skipped.

## Standing rules

1. Tune lexicons, prompts and router thresholds on the **dev** split only.
2. Run the **test** split once per release, and never to chase a number.
3. Run 4 seeds per task per condition at temperature 0.7, plus a temperature-0 pass@1 check.
4. Report bootstrap 95% intervals. A gain counts only when the **paired** bootstrap 95%
   interval of the per-task difference excludes 0 (`harness.metrics.paired_bootstrap_ci`;
   both conditions run on the same tasks). Decided at G0 in place of the brief's
   non-overlap rule, which on 41 Hinglish dev tasks would need a gain of about 30 points.
5. Freeze model file hashes, quant files and prompts in every results file.
6. The out-of-scope table in the brief is the contract. New ideas go into GitHub issues
   labelled `v2`.
7. One change per PR, with a conventional-commit title. Use the PR template.

## Launch target (written at G0 on 2026-10-24, then never moved)

Model: Qwen3.5-4B Q4_K_M. The target is checked **once, on the test split**, at Phase 4.
"Best baseline" means the better of the raw model and the strong system prompt, per language.
The test baselines are measured in that same Phase 4 run.

| Metric | Baseline (dev, seeds 0–3) | Target (test) |
|---|---|---|
| Hinglish pass^4, gateway on vs best baseline | raw 0.341, prompt **0.463** | ≥ best baseline **+ 10 pts**, paired 95% CI of the gain > 0 |
| English pass^4, gateway on vs raw | raw **0.824**, prompt 0.765 | paired 95% CI lower bound of the change ≥ −3 pts |
| Hinglish wrong-value execution rate | raw **34.8%**, prompt 32.3% | below raw, paired 95% CI of the change < 0 |
| Added p50 latency, canonicalizer only | n/a | < 20 ms |

### G0 baseline (dev, Qwen3.5-4B Q4_K_M, 4 seeds, temperature 0.7)

| Language (tasks) | pass@1 | pass^4 | Schema-valid | Wrong-value | p50 / p95 latency |
|---|---|---|---|---|---|
| English (85) | 0.856 [0.78, 0.92] | 0.824 [0.74, 0.89] | 96.8% | 7.6% | 1.3 s / 3.5 s |
| Hindi (85) | 0.512 [0.41, 0.61] | 0.447 [0.34, 0.55] | 95.3% | 33.2% | 1.3 s / 8.3 s |
| Hinglish (41) | 0.463 [0.33, 0.60] | 0.341 [0.20, 0.49] | 95.1% | 34.8% | 1.4 s / 4.6 s |

- **Reproducibility:** re-running seeds 0–3 gives identical numbers (llama-server is
  deterministic per seed). A fresh run with seeds 4–7 stays inside every interval: pass^4
  moves by at most 2.4 points, and Hinglish wrong-value by 6.1 points.
- **Strong prompt:** Hinglish pass^4 +12.2 points (paired CI [+0.0, +26.8]), English −5.9
  points (paired CI [−11.8, −1.2]: a real loss), Hindi no change. So prompting alone is not a
  free fix.
- **The failures are the target problem:** "paanch sau" → ₹50,000, "dedh crore" → 8 crore,
  "saade nau baje" → 21:00, "parson" → today, and a transfer executed to a 9-digit phone.
- Reports: `harness/reports/g0-qwen3.5-4b-Q4_K_M/` (`raw-a`, `raw-b`, `raw-seeds4-7`, `prompt`).

### G0 grid: compression (claim C1), raw model, dev, seeds 0–3

pass^4 per language. The change is 4-bit minus 8-bit, with a paired 95% CI.

| Model | Language | Q8_0 | Q4_K_M | Change | Schema-valid (Q8→Q4) | Wrong-value (Q8→Q4) |
|---|---|---|---|---|---|---|
| Qwen3.5-4B | English | 0.776 | 0.824 | +4.7 [0.0, +10.6] | 97% → 97% | 7.9% → 7.6% |
| Qwen3.5-4B | Hindi | 0.376 | 0.447 | **+7.1 [+1.2, +14.1]** | 96% → 95% | 31.8% → 33.2% |
| Qwen3.5-4B | Hinglish | 0.390 | 0.341 | −4.9 [−17.1, +7.3] | 95% → 95% | 37.8% → 34.8% |
| Llama-3.2-3B | English | 0.259 | 0.294 | +3.5 [−1.2, +9.4] | 42% → 46% | 10.0% → 8.5% |
| Llama-3.2-3B | Hindi | 0.094 | 0.129 | +3.5 [−2.4, +9.4] | 40% → 44% | 21.2% → 20.3% |
| Llama-3.2-3B | Hinglish | 0.146 | 0.146 | 0.0 [0.0, 0.0] | 32% → 31% | 17.7% → 15.9% |

- **C1 is not supported at this scale.** Going from 8-bit to 4-bit never hurts Hindi or
  Hinglish more than English. The only change whose CI excludes zero is a Hindi *gain* for
  Qwen. A possible cause is the unsloth imatrix used for that 4-bit file (untested). Per the
  brief's fallback, the paper leads with the **language gap and wrong-value execution**, which
  hold at both precisions. C1 becomes an analysis ("compression is not the problem here"), and
  Phase 3's controlled std-vs-Indic imatrix quants should test it properly.
- **Llama-3.2-3B often breaks the tool-call format.** Only 31–46% of its calls are
  schema-valid. Numbers come back as strings (`"weight_kg": "1"`), and 7–15% of trials are
  output llama-server cannot parse (scored as failed trials, `error` field). Its low
  wrong-value rate is a side effect: most calls fail schema validation before a value can be
  wrong. This makes Llama the stronger test case for Phase 1's grammar layer.
- Reports: `harness/reports/g0-{qwen3.5-4b,llama3.2-3b}-{Q8_0,Q4_K_M}/raw-a`
  (`scripts/baseline_grid.sh`).

Measured seconds per call: **2.69 s mean, 1.81 s p50, 7.3 s p95** (Qwen3.5-4B Q4_K_M, RTX 3050
6 GB, thinking off, 211 dev tasks, 2026-10-24). With thinking on, a call takes ~7.9 s, so the
grid runs with thinking off. Launch grid budget: ~24k calls × 2.69 s ≈ **18 GPU-hours**. The
brief assumed 3 s/call, ~24k calls and ~20 h. This is under the 6 s fallback threshold.

---

## Phase 0: Setup and baseline (Week 1, ~18 h) → G0

**Repo and CI** (done in the initial scaffold)
- [x] uv project, src layout, ruff, mypy, pytest config
- [x] Typed stage interfaces: `server/`, `router/`, `grammar/`, `canon/`
- [x] Harness core: `schema.py`, `metrics.py`, `split.py`, `score.py`, `leakage.py`
- [x] CI gates 1, 2, 3 and 10, plus the split-lock check
- [x] Push the branch, open the first PR, confirm CI is green on GitHub (PR #1, merged)

**Backend**
- [x] Build llama.cpp with CUDA in `~/tools/llama.cpp` (commit df9beac, `-DCMAKE_CUDA_ARCHITECTURES=86`)
- [x] Shortlist: **Qwen3.5-4B** (primary) and **Llama-3.2-3B** (second family), each at Q8_0
      and Q4_K_M, plus **Qwen3.5-0.8B** Q8_0 for the CI smoke gate. Files in `~/models/`
- [x] Qwen3.5-4B emits native tool calls via `scripts/llama_server.sh` (`--jinja`)
- [x] Llama-3.2-3B emits native tool calls (but often malformed; see the G0 grid)
- [x] Qwen3.5-0.8B Q8_0 emits native tool calls too (English and Hinglish weather query, valid JSON args)
- [x] Record the GGUF files and SHA256 hashes in `harness/models.yaml`
- [x] Time one call and fill in the budget above (2.69 s: no fallback needed)

**Task sets** (format: `harness.schema.Task`, one JSON line per task)
- [x] `bfcl_hi`: `harness/importers/bfcl.py` reads the BFCL-Hi JSON directly. 150 tasks
      (60 simple, 50 multiple, 7 parallel, 8 parallel_multiple, 25 irrelevance)
- [x] `bfcl_en`: paired Gorilla BFCL v4 live originals. Licence is **Apache-2.0**. Both
      languages use BFCL-Hi's (v2) functions and answers; pairs whose answer changed in v4
      are dropped
- [x] `bfcl_hinglish`: first 89 rewrites (AI-drafted, then reviewed by a native Hindi speaker
      and an AI pass, 2026-10-29; 9 fixes applied)
- [x] Hinglish grown to 140 rewrites (57 dev, 83 test). The last 51, all in test, were drafted
      by Claude on 2026-10-29 and had only an AI pass, so they are marked `native_checked: false`
      (CSV for reviewers: `private/review/hinglish_rewrites_batch3.csv`). 4 test tasks with
      non-English originals (Korean, Thai, Chinese, one meta-prompt) have no Hinglish version,
      so 150 is not reached.
- [x] `value_heavy`: 50 scenarios × 3 languages, 11 tools, including 3 `clarify` scenarios
      where asking back is the only correct answer (AI-drafted, then native-reviewed by a Hindi speaker, 2026-10-29; 11 fixes applied, "kal" trap in statement-01 kept)
- [x] Splits frozen in `harness/tasks/SPLITS.lock`: 211 dev / 286 test tasks at G0, re-locked on
      2026-10-29 to **250 dev / 338 test** after the Hinglish growth and the native-review fixes
      (one BFCL pair dropped from test because its question repeats a dev task). The G0
      baseline numbers below are on the original 211-task dev set (see docs/DATA.md). Rebuilding from
      pinned upstream revisions reproduces them byte-for-byte (`harness/tasks/README.md`)
- [x] Test-split policy: **hashed-private**. Test tasks and their sources live in the private
      repo `Satyanshgaur/vaad-private` (`scripts/private_sync.sh`). Only hashes are public:
      `SPLITS.lock`, plus `test_ngrams.txt` so gate 10 runs in CI without the text

**Harness**
- [x] `run.run_trial`: call the backend, parse `tool_calls`, score with `score.calls_match`
- [x] Wrong-value detection: right functions, schema-valid arguments, but the call is incorrect
- [x] Report writer: `harness/reports/<run>/results.jsonl`, `summary.json`, JSONL traces
- [x] Summary: pass@1, pass^4, schema-valid, wrong-value, p50/p95 latency, with 95% CIs, by
      language (flag rate arrives with the gateway)

**Baseline**
- [x] Raw model on dev, 4 seeds, run **twice**, plus a seeds 4–7 run (`scripts/baseline_g0.sh`)
- [x] Strong-prompt baseline (`harness/prompts/strong_system.txt`)
- [x] Fill in the launch target table above
- [x] Same baseline for Llama-3.2-3B and for both Q8_0 quants (C1 not supported; see above)
- [x] Grow Hinglish dev past 41 tasks before G2: now 80 Hinglish dev tasks (57 BFCL + 23 value-heavy).
      The G0 raw baseline must be re-run on the current dev set before comparing to it

**G0 passed on 2026-10-24** (Qwen3.5-4B Q4_K_M): runs reproduce, splits are locked, and the
target is written down.

**G0 exit:** the two raw runs agree within their intervals, `SPLITS.lock` is committed, and
the launch target is written down.
**Fallback:** if Hinglish pass^4 is already close to English, move the claim to smaller or
4-bit models, or lead with the wrong-value execution rate.

## Phase 1: Proxy, grammar, CI (Weeks 2–3, ~30 h) → G1

**Week 2: proxy**
- [x] `server/backend.py`: httpx `AsyncClient` per backend, with timeouts and error mapping
- [x] `server/routes.py`: `/v1/chat/completions` (non-streaming, with tools) and `/v1/models`.
      `stream: true` is refused with 400 when the gateway is on and streams through when it is off
- [x] `gateway_enabled: false` gives a byte-faithful passthrough
- [x] One JSONL trace per request: lang, tier, raw args, canonical args, decision, ms per stage
      (lang, canonical args and decision stay empty until langid and the canonicalizer land)
- [x] Gate 7: contract tests in `tests/integration/` using a `respx`-mocked backend. Check the
      OpenAI response shape and that passthrough with the gateway off changes nothing
- [x] Gate 9: smoke eval on 50 dev tasks with the ~0.5B model on the CI CPU, 1 seed. Compare
      the schema-valid rate to the stored `harness/reports/smoke_baseline.json`
- [ ] Kaggle notebook (a): reproduce the baseline on free T4s

**Week 3: grammar and repair**
- [x] `grammar/tighten.py`: add `pattern`, `enum` and `maxLength`. Dates get an ISO pattern.
      Numbers stay numbers. Drop keywords llama.cpp does not support
- [x] `grammar/validate.py`: check again after generation (the jsonschema validator already exists)
- [x] Guided retry: one retry with the validator errors added to the prompt
- [x] Flag response: an assistant message carrying the clarification text plus a `vaad_flag`
      field, instead of a `tool_call`
- [x] Ablation switch: strict date grammar versus loose grammar plus canonicalization
      (`grammar.date_grammar` in the config; `scripts/grammar_ablation.sh` runs both on dev)

**G1 exit:** passthrough is identical to calling the raw backend, the schema-valid rate is at
least 99% with grammar on, and gates 1–9 run in CI.

**G1 passed on 2026-10-30** (schema-valid 100% on the current dev set, strict and loose; gate 7
passes; the gates that exist at this phase run in CI). No accuracy gain from grammar and retry
alone: see RESULTS R7. Strict stays the default.

## Revised plan (2026-10-31): what the Phase 1 follow-up results change

Evidence: RESULTS R9-R14; market view and voice strategy in [PRODUCT.md](PRODUCT.md).
The project is now **spoken-value grounding** (numbers, money, fractions, times, relative dates,
phones, units; Roman and Devanagari; with abstention), delivered as a small library plus a voice
middleware, with the gateway as a thin wrapper. Hindi (Devanagari) understanding is out of scope.

**Cut:** Phase 3 (Indic quants, router). Calibration and Indic calibration were not shown (R14),
and nothing suggests routing is needed. Kaggle notebook (c) goes with it.

**Evidence track (runs in parallel with Phase 2; each item blocks a later claim):**
- [x] **Open data first (2026-10-31, OPEN_DATA.md):** MASSIVE hi-IN gives 1,073 time-slot, 2,563
      date-slot and 410 "kal" utterances with English-parallel gold; prevalence of dedh/sava/lakh words
      is rare in general text (fractions 0.2%, lakh/crore/sau 0.8% of assistant commands). Collection
      floors shrink to 100 typed and 120 spoken, money/delivery/measure focused.
- [ ] **ASR-output test (decides the voice pitch):** about 300 spoken utterances from the
      value-heavy templates, several native speakers, through Sarvam Saaras v3 (transcribe,
      verbatim, codemix), Gnani Vachana and Whisper; count unresolved spoken values reaching the LLM.
      Needs a Sarvam key and 3-5 speakers.
- [ ] **Independent held-out set:** native speakers who have not seen the lexicons say requests in
      their own words, with their own gold values; split into tuning and held-out halves; scored
      once. Blocks every canonicalizer claim. No author assigned yet.
- [x] **Typed requests, first batch:** 224 messages from 8 writers (RESULTS R16). Spoken-form number words
      in 8.9% of messages, highly writer-dependent (one writer 12 of 28, seven writers 0-4 of 28); digits
      in 80%. Used as development data. A second batch of 196 messages from 7 new writers was scored
      once as the held-out check (RESULTS R17): the parsers find 90-100% of the card values, matching
      development. Consented private chats
      (not published; notes kept in the private repo) informed more parser fixes. **Still needed:** the voice
      recordings.
- [ ] **Bigger models:** value-heavy on one 8-9B local model and one hosted model, to see whether
      the gap is a small-model problem.
- [ ] **Rescoring audit:** 52 rows in `private/review/rescore_audit.csv`; needs a native reviewer.
- [ ] Literature/prior-art check against indic-punct, NeMo-text-processing, hindi-normalize,
      dateparser and in-house voice-app code (PRODUCT.md section 2) before any novelty claim.

**Decision gates (written before the data exists):**
- **Proceed to the full product** if spoken-form values reach the LLM in >= 10% of voice requests
  after the ASR's own ITN, or >= 3% of typed requests, **and** the normalizer gains >= 25 points
  on the held-out set for a 3-4B model **and** an 8-9B model does not already pass value-heavy
  Hinglish (>= 80%).
- **Reposition as benchmark and paper only** if real requests rarely contain such values, or a
  mainstream ASR plus a bigger model already clears them.
- **Voice sub-gate:** if Sarvam Saaras v3 transcribe mode resolves >= 90% of the utterances
  (fractions, times, relative dates included), the voice pitch becomes open-source/on-device ASR,
  verbatim-mode compliance and the abstention/audit guarantee, not "fixes the ASR output".

**Phase 2 additions:** the three integration arms from one parser core (pre-annotate, post-verify,
both), measured on dev only and frozen before any held-out or test scoring; the Pipecat and LiveKit
middleware and a high-value read-back guard; a demo whose failure is visible. **Phase 4/5
additions:** the voice benchmark, the design-partner pilots, and the artifacts (dataset, benchmark,
preprint, demo, blog) which the author reviews before anything is published.

## Phase 2: Canonicalizer (Weeks 4–5, ~35 h) → G2

**Week 4: numbers, money, units, phones**
- [x] Lexicons (YAML, with provenance in each PR): number words in Hinglish and Devanagari (0-99,
      multipliers, fractions, verb and follower cues; AI-written 2026-10-31, **not native-reviewed**),
      fractions (aadha, dedh, dhai, saade, sava, paune), lakh/crore, currency words, units
- [x] `numbers.py`, `money.py` done; [ ] `units.py`, `phones.py` to do. Every parser returns
      `Canonicalized(value, confidence, source span, reason)`
- [x] Context handling for ambiguous words, e.g. "do" means *two* in "do kilo" but *give* in
      "bhej do"
- [ ] Use NeMo Hindi ITN as a reference or fallback for Devanagari spoken forms

**Week 5: dates, times, decisions**
- [x] `dates.py`: aaj, kal, parson, narson, agle/pichhle + weekday, day-month, N din baad/pehle, tarikh
      (no `dateparser` fallback needed yet)
- [ ] "kal" resolver: verb tense ("bhej do" or "karna hai" → future; "aaya tha" or "kiya tha" →
      past), then field meaning (e.g. `delivery_date` → future), otherwise **flag**
- [x] `times.py`: subah, dopahar, shaam, raat with baje, saade, sava, paune, am/pm, durations
- [ ] `canonicalize()`: the schema chooses the value type. Free-text fields are never changed
- [ ] `decide.py` thresholds tuned on dev (the decision logic already exists)
- [ ] Gate 4: `tests/golden/canon_cases.yaml` with 300+ cases (237 so far)
- [x] Gate 5: hypothesis tests for round trips, idempotence, and free text left untouched (numbers, times, dates)
- [ ] Gate 6: no value invention. Every output traces to a span in the user turn or to the
      reference date
- [ ] Gate 8: pytest-benchmark p95 under 20 ms for 1,000 calls, and no more than 25% slower than main
- [ ] Turn on coverage for `vaad.canon` (`--cov-fail-under=90`) in CI
- [ ] Literature check (brief, "Where to look") before making any novelty claims
- [ ] Draft the canonicalization gold set as a dataset with a datasheet

**G2 exit:** Hinglish dev pass^4 rises with intervals that do not overlap, English is no
worse, the wrong-value rate falls, and there are 300+ golden cases. Email the closest authors
once this passes.

**H9 result (2026-10-31, RESULTS R19):** the normalizer recovers 87-114% of the spoken-value gap on all three
models (annotate alone 87-107%), cutting silent wrong values from about half to about zero, at a cost of 1-5
points of English BFCL and more questions. The pre-registered rule fails only on its English-regression clause.
Next: the independent held-out set, and deciding between `annotate` and `both` on data that is not dev.

## Phase 3: Router and quants (Week 6, ~17 h) → G3  (CUT 2026-10-31, see the revised plan)

- [ ] `router/langid.py`: Devanagari script ratio plus a Hinglish word-list score. Returns
      en, hi or hinglish with a confidence, in under 1 ms
- [ ] `router/difficulty.py`: number of tools offered, multi-call cues, numbers or dates in the turn
- [ ] `router/policy.py`: rules read from config, thresholds tuned on dev
- [ ] `quants/`: calibration text, `build.sh` (imatrix → Q4_K_M, standard versus Indic), `card.py`
- [ ] Kaggle notebook (c): build an Indic quant

**G3 exit:** the router beats both single tiers on accuracy per unit of latency on dev, and the
Indic-calibrated quant has been compared with the standard one on dev.

## Phase 4: Test run, docs, demo (Week 7, ~17 h) → G4

- [ ] The one test-split run: full grid, ablations (grammar only, canonicalizer only, router
      only) and baselines (raw, strong prompt, blind retry). Commit the CSV and traces
- [ ] README with the results table and a quickstart that takes under 5 minutes
- [ ] Dockerfile, a GHCR publish workflow and a PyPI publish workflow
- [ ] `examples/order_agent/`, plus the demo video
- [ ] Kaggle notebook (b): run the gateway on your own tools
- [ ] Draft the write-up

**G4 exit:** as defined in the brief.

## Phase 5: Launch (Week 8, ~13 h)

- [ ] arXiv preprint and blog post
- [ ] Hugging Face datasets with datasheets: BFCL-Hinglish, the value-heavy set, the gold set.
      Mirror them on Kaggle
- [ ] Hugging Face quants with reliability cards
- [ ] Zenodo DOI for the release
- [ ] Posts, emails to researchers, issue triage

---

## Follow-up experiments (pre-registered in PREREG.md, 2026-10-30)

Run in this order, on dev only, thresholds fixed beforehand:
- [x] Paired pass^4 English vs Hinglish on matched tasks (`harness/compare.py`): existing runs
      are inconclusive on 18 pairs; see RESULTS R6b
- [x] Raw dev runs on the current dev set: Qwen3.5-4B, Granite-4.0-micro, Phi-4-mini (0 tool
      calls: template mismatch), Llama-3.2-3B (below floor); third family Ministral-3-3B added
      by amendment A2 and queued. H1 inconclusive until it runs; H1b stands (RESULTS R10)
- [x] Field-aware rescoring of BFCL-Hi (`harness/rescore.py`): done, exploratory. Human audit of
      about 50 cases (`private/review/rescore_audit.csv`) still to do before H2/H3 can support a claim
- [x] Qwen3.5-4B Q4_K_M and Q3_K_M built without an imatrix (`scripts/make_quants.sh`), H4: C1 not
      supported at Q3
- [x] Qwen3.5-0.8B on the full dev set, H5 (descriptive)

**Outcome:** H1 does not stand, H1b stands (RESULTS R11, PREREG outcome). Phase 2 goes ahead
narrowed to spoken numbers, dates and times. H7 (RESULTS R12): a worked-conversion prompt
recovers 7-27% of the gap and costs English 3-10 points, so prompting does not replace the
canonicalizer. H6 (RESULTS R13): romanizing Hindi hurts, translate-first closes 26-40% of the Hindi gap and
7% of the spoken-value gap. H8 (RESULTS R14): the 14.5-point unsloth effect is roughly allocation
+ calibration and cannot be split; Indic calibration not shown. The independent test set has no
author yet.

Deferred to v2: multi-turn tasks; voice clips and real Hinglish requests (Sarvam/Gnani);
models above 4B; quants below Q3.

## Things only you can do

- [x] Build llama.cpp and download the candidate GGUFs
- [x] Find native Hindi speakers to check the task sets: two found (one per set, 2026-10-29).
      Still open: a reviewer for the 51 batch-3 test rewrites, and the lexicons (Phase 2)
- [x] Confirm the Gorilla BFCL licence (Apache-2.0) and each base model's licence for quants
- [ ] Choose the strong tier for the demo: a local 8-bit model on Kaggle, or a hosted Indic API
- [x] Write the first Hinglish and value-heavy tasks (AI-drafted, native-reviewed)

## Open questions (from the brief)

- [x] Name and licence: **vaad**, Apache-2.0.
- [x] Which base models: Qwen3.5-4B + Llama-3.2-3B (both licences allow redistributing quants;
      Llama needs a "Built with Llama" attribution).
- [x] Who are the native-speaker reviewers? Two for the data (names in `checked_by`); more are
      needed for the lexicons and for inter-annotator agreement
- [ ] Which strong tier for the demo?


## Plan (2026-12-26): back on GitHub, audio decides

Status on 2026-12-26: v1.1.0 on PyPI, 572 tests pass, no commits from 2026-11-15 to 2026-12-26. Development is back
on GitHub (restored in full; the Codeberg move is reverted). Every native-review sheet in `private/review/` is
still empty, and of the four inputs to the revised plan's decision gate only the 9B model is measured (R25).
Feature work pauses until the evidence below exists. Forcing function: Interspeech 2027 (paper deadline about
2027-02-09/10; confirm on the official call), which fits a result on speech. Fallbacks: LangCode @ NAACL 2027
(2027-02-05) and SLT-Eval @ COLING 2027 (2027-01-22).

- [x] Move development back to GitHub; CI runs on every PR again (PR 61).
- [ ] **Hosted models** on value-heavy Hinglish (dev): one or two hosted frontier models and one Indian model
      (Sarvam). Pre-register first. If they pass, the market is on-prem and small models; if they fail, that is the
      headline.
- [ ] **Audio, step 0 (no recordings):** mine IndicVoices/Kathbath reference transcripts that contain a value; run an
      open ITN over them and count disagreements with vaad's parse (DUAL_TRANSCRIPT.md, scoping only).
- [ ] **Audio, step 1:** about 120 recordings from 3-5 speakers (AUDIO_SPEC.md), through Sarvam (current model,
      transcribe and verbatim), one open model (IndicConformer or Whisper) and one more engine, in both output modes.
      Pre-register the metrics and the dual-transcript adoption rule in PREREG.md first.
- [ ] **Build `cross_check`** (DUAL_TRANSCRIPT.md) and the optional second transcript in the Pipecat and LiveKit
      guards, frozen before the held-out audio is scored.
- [ ] **Native review:** REVIEWER_NEEDS R3 (lexicon) and R4 (independent writers) first, then R1, R2, R5, R6.
- [ ] **End-to-end demo:** the same agent with and without the guard, including the ask-and-answer loop.
- [ ] **Paper:** cite VoiceAgentBench (arXiv 2510.07978) and the BFCL-Hi paper (arXiv 2508.19831); arXiv preprint,
      then the venue above. The author reviews every artifact before it is published.
- [ ] **Outreach** after the audio result: Bolna, the VoicERA/Bhashini open stack (pluggable components), the
      Pipecat and LiveKit communities.

## Audio is v2 (decided 2026-11-05)

Recordings are hard to arrange, so voice evaluation moves to v2. The requirements are written in
[AUDIO_SPEC.md](AUDIO_SPEC.md). Until then the product is claimed for text only (typed chat and ASR
transcripts are untested), and every voice statement in the docs stays an open question.
