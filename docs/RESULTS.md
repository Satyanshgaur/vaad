# Results log

Every measured number in one place, with where it came from. Add a section for each new run;
never edit an old one. See METHODS.md for what each metric means and DATA.md for the dev set.

**Caveat that applies to everything here:** these are all **dev-split** numbers. The test
split has not been run (it runs once, at Phase 4).

Setup for all runs unless stated: llama.cpp commit `df9beac` (CUDA, sm_86), RTX 3050 6 GB
laptop GPU, `--jinja`, all layers on GPU, context 8192, temperature 0.7, seeds 0-3, thinking
off for Qwen3.5, `max_tokens` 512. Model files and hashes: `harness/models.yaml`.

## R1. G0 baseline: the language gap (2026-10-24)

Qwen3.5-4B Q4_K_M, raw, dev (**the original 211-task dev set**: English 85, Hindi 85, Hinglish 41).
Report: `harness/reports/g0-qwen3.5-4b-Q4_K_M/raw-a` (a second identical run `raw-b`).

| Language (tasks) | pass@1 | pass^4 | Schema-valid | Wrong-value | p50 / p95 latency |
|---|---|---|---|---|---|
| English (85) | 0.856 [0.78, 0.92] | 0.824 [0.74, 0.89] | 96.8% | 7.6% | 1.3 s / 3.5 s |
| Hindi (85) | 0.512 [0.41, 0.61] | 0.447 [0.34, 0.55] | 95.3% | 33.2% | 1.3 s / 8.3 s |
| Hinglish (41) | 0.463 [0.33, 0.60] | 0.341 [0.20, 0.49] | 95.1% | 34.8% | 1.4 s / 4.6 s |

- Re-running seeds 0-3 gives identical numbers (deterministic per seed). A fresh run with seeds
  4-7 (`raw-seeds4-7`) stays inside every interval: pass^4 moves by at most 2.4 points,
  Hinglish wrong-value by 6.1 points.
- **Headline:** English 0.82 vs Hinglish 0.34 pass^4, and about a third of Hindi and Hinglish
  calls execute with a wrong value. Schema validity is about 95% in every language, so the
  failures are in *values*, not format.
- Failure examples: "paanch sau" gave 50,000 rupees; "dedh crore" gave 8 crore; "saade nau
  baje" gave 21:00; "parson" gave today; a transfer executed to a 9-digit phone number.

## R2. Strong-system-prompt baseline (2026-10-24)

Same model and dev set, with `harness/prompts/strong_system.txt` (report `.../prompt`).

| Language | Change in pass^4 vs raw (paired 95% CI) | Wrong-value |
|---|---|---|
| Hinglish | **+12.2 points** [+0.0, +26.8] | 32.3% (raw 34.8%) |
| English | **-5.9 points** [-11.8, -1.2] (a real loss) | n/a |
| Hindi | no change | n/a |

Prompting alone is not a free fix: it helps Hinglish a little and hurts English. Best
baseline for the launch target: Hinglish prompt (0.463), English raw (0.824).

## R3. G0 grid: compression, claim C1 (2026-10-24 to 25)

pass^4, raw model, dev (original 211 tasks), 4 seeds. Change = 4-bit minus 8-bit, paired 95% CI.
Reports: `harness/reports/g0-{qwen3.5-4b,llama3.2-3b}-{Q8_0,Q4_K_M}/raw-a`.

| Model | Language | Q8_0 | Q4_K_M | Change | Schema-valid (Q8 to Q4) | Wrong-value (Q8 to Q4) |
|---|---|---|---|---|---|---|
| Qwen3.5-4B | English | 0.776 | 0.824 | +4.7 [0.0, +10.6] | 97% to 97% | 7.9% to 7.6% |
| Qwen3.5-4B | Hindi | 0.376 | 0.447 | **+7.1 [+1.2, +14.1]** | 96% to 95% | 31.8% to 33.2% |
| Qwen3.5-4B | Hinglish | 0.390 | 0.341 | -4.9 [-17.1, +7.3] | 95% to 95% | 37.8% to 34.8% |
| Llama-3.2-3B | English | 0.259 | 0.294 | +3.5 [-1.2, +9.4] | 42% to 46% | 10.0% to 8.5% |
| Llama-3.2-3B | Hindi | 0.094 | 0.129 | +3.5 [-2.4, +9.4] | 40% to 44% | 21.2% to 20.3% |
| Llama-3.2-3B | Hinglish | 0.146 | 0.146 | 0.0 [0.0, 0.0] | 32% to 31% | 17.7% to 15.9% |

- **C1 (compression hurts Hindi/Hinglish more than English) is not supported at this scale.**
  Going from 8-bit to 4-bit never hurts Hindi or Hinglish more than English; the only change
  whose interval excludes zero is a Hindi *gain* for Qwen. Possible cause, untested: the
  unsloth imatrix calibration used for that 4-bit file.
- Llama-3.2-3B often breaks the tool-call format: only 31-46% of its calls are schema-valid;
  numbers arrive as strings (`"weight_kg": "1"`); 7-15% of trials are output llama-server cannot
  parse. Its low wrong-value rate is a side effect (calls fail schema validation first).
- Consequence for the paper: lead with the **language gap and wrong-value execution**, which
  hold at both precisions; C1 becomes an analysis. Phase 3's controlled standard-vs-Indic
  imatrix quants should test the calibration question properly.

## R4. Cost and timing (2026-10-24)

Qwen3.5-4B Q4_K_M, 211 dev tasks, thinking off: **2.69 s mean, 1.81 s p50, 7.3 s p95** per call.
With thinking on: about 7.9 s per call. Launch grid: about 24,000 calls x 2.69 s, about 18 GPU
hours. Report: `harness/reports/w1-timing-qwen4b-q4`.

## R5. Gate 9 smoke baseline (2026-10-29)

Qwen3.5-0.8B Q8_0, CPU, 50 dev tasks (spread over every source and language), temperature 0.
Local: schema-valid **0.98**, correct 0.54 (`harness/reports/smoke_baseline.json`). GitHub
Actions runner: schema-valid 0.98, correct 0.56; the whole job took 4.2 minutes on PR 5 and
5.6 minutes on PR 6. The gate fails below 0.88.

## R6. Proxy checks (2026-10-29)

- Real 0.8B llama-server through the gateway: a Hinglish weather request returns the right
  call; one trace line with backend time 750 ms; `/v1/models` relayed.
- Strict date grammar accepted by llama-server and produces well-formed ISO dates; one
  observed confident-wrong date ("kal" with today = 2026-10-24 gave 2026-10-24).

## R6b. Paired language gaps from existing runs (2026-10-30, exploratory)

`python -m harness.compare <results.jsonl ...>`: pass^4 difference (second language minus
English) on **matched** `pair_id`s, bootstrap CI over tasks. Raw G0 runs use the original dev
set, so BFCL-Hinglish has only **18** matched pairs there; the gateway run uses the current dev
set (57 pairs). This is exploratory; the pre-registered version (H1) uses raw runs on the
current dev set (see PREREG.md and R8).

| Run | BFCL Hinglish - En | BFCL Hindi - En | Value-heavy Hinglish - En | Value-heavy Hindi - En |
|---|---|---|---|---|
| Qwen3.5-4B Q4_K_M raw (G0) | -22.2 [-44.4, 0.0] (18) | -35.5 [-48.4, -22.6] (62) | -65.2 [-82.6, -43.5] (23) | -43.5 [-65.2, -26.1] (23) |
| Qwen3.5-4B Q8_0 raw (G0) | -5.6 [-27.8, +16.7] (18) | -37.1 [-50.0, -24.2] (62) | -60.9 [-78.3, -39.1] (23) | -47.8 [-69.6, -26.1] (23) |
| Llama-3.2-3B Q4_K_M raw (G0) | -5.6 [-22.2, +11.1] (18) | -21.0 [-32.3, -9.7] (62) | -17.4 [-34.8, -4.3] (23) | -4.3 [-21.7, +8.7] (23) |
| Llama-3.2-3B Q8_0 raw (G0) | 0.0 [-16.7, +16.7] (18) | -17.7 [-29.0, -8.1] (62) | -13.0 [-26.1, 0.0] (23) | -13.0 [-26.1, 0.0] (23) |
| Qwen3.5-4B Q4_K_M, **gateway on, strict** (G1, current dev) | **-12.3 [-22.8, -1.8] (57)** | -33.9 [-46.8, -21.0] (62) | -65.2 [-82.6, -43.5] (23) | -43.5 [-65.2, -26.1] (23) |

(Values in points of pass^4; the matched-pair count is in parentheses.) Findings:
- On the 18-pair G0 sets every BFCL Hinglish-vs-English interval includes 0 (Qwen Q4 touches
  it), so those runs cannot decide the consistency question. The only 57-pair run excludes 0
  but is one model with the gateway on.
- Per-trial accuracy (pass@1) on Hinglish BFCL is near English (0.79 vs 0.80), yet pass^4
  differs by 12 points: the Hinglish deficit is **inconsistency across seeds**, not a lower
  per-try success rate. An earlier statement of "near parity" referred to pass@1 only.
- Value-heavy gaps are large and clear for Qwen at both precisions and smaller for Llama.
- The BFCL Hindi gap is large for every model, but see R6c: much of it is the answer key.

## R6c. Where the Hindi "wrong values" come from (2026-10-30, exploratory)

Qwen3.5-4B Q4_K_M, gateway on, current dev, BFCL-Hi. Of 83 single-call string mismatches, 44
had a Devanagari prediction; **43 of those are free-text fields** (`content`, `Title`,
`MetaDescription`, `keyword`, `query`, `new_alarm_name`...), one is an actor name (`starring`).
None are enums or ids. The model kept the user's language in free text while the BFCL-Hi answer
key kept English. One genuine error: a Devanagari URL slug (`UrlName`). So the BFCL Hindi gap
mixes real failures with an answer-key artifact; field-aware rescoring (H2) quantifies it.

Failure mix, Hinglish: wrong-value 65-70% of failures, wrong tool or missing arg 26-31%,
schema-invalid 5%. Among wrong-value arguments in Hinglish: 43 numbers, 10 times, 4 dates,
14 strings, 11 other.

Only 16 of the 57 dev BFCL-Hinglish tasks need a number, date or time value, and at most 8 of
those use a spoken form: BFCL-Hinglish barely tests normalization. Value-heavy is the only set
that does, and it was written adversarially (traps by design).

## R6d. First look at field-aware rescoring (2026-10-30, exploratory, unaudited)

`harness/rescore.py` with the pre-registered rules, bge-m3 embeddings, tau = 0.80 (the
provisional value; the audit has not been done, so nothing here supports a claim). Applied to
the Qwen3.5-4B Q4_K_M gateway run (`g1-strict`).

- **50 of 1,000 trials changed** from wrong to right.
- BFCL Hindi minus English: **-33.9 -> -32.3** points. BFCL Hinglish minus English: -12.3 ->
  -15.8 (English gained a little too, since rescoring applies to every language). Value-heavy:
  unchanged.
- **Correction to R6c / earlier discussion:** the Devanagari free-text mismatches are real but
  concentrated in about 7 of the 62 Hindi dev tasks (todo content, titles, alarm label, search
  queries, news keyword), and several of those tasks also fail on other arguments. The answer-key
  artifact explains **roughly a tenth of the Hindi gap, not most of it.** An earlier statement
  that the gap was "mostly a scoring artifact" was wrong.
- What the rest of the Hindi errors are (seed 0, single-call tasks): free text 12, identifier
  11 (a Devanagari URL slug, a Devanagari track name inside a `track:... artist:...` query, a
  wrong command, rating 5 vs 4.0, dict-shaped params), names 5 (`Rutherford, NJ` vs `Rutherford`,
  a near-miss actor name, missing state). Not all of these are Hindi-specific.
- **Classifier limit (pre-registered, so not changed after seeing this):** arrays of user
  utterances with names like `faq_describe_telephone_banking_start` are classified as
  identifiers, so a Hindi list where English was expected still scores wrong. The rules default
  unplaceable fields to exact, so rescoring here *under*-counts the artifact. A looser classifier
  can be reported as a clearly labelled exploratory variant, or added by a dated amendment.

## R7. G1 grammar ablation: strict vs loose date grammar (2026-10-30)

Qwen3.5-4B Q4_K_M through the gateway (schema tightening, validation, one retry) on the
**current 250-task dev set**, 4 seeds, temperature 0.7, thinking off. Reports:
`harness/reports/g1-strict`, `g1-loose` (results, summary, gateway trace). The loose run was
interrupted twice by out-of-memory kills of llama-server and finished with `--resume`; one
in-flight request appears twice in its gateway trace (1001 lines).

| Language (tasks) | Grammar | pass@1 | pass^4 | Schema-valid | Wrong-value | Flag rate |
|---|---|---|---|---|---|---|
| English (85) | strict | 0.829 | 0.788 [0.69, 0.87] | 100% | 9.1% | 1.2% |
| English (85) | loose | 0.826 | 0.788 [0.69, 0.87] | 100% | 9.1% | 1.2% |
| Hindi (85) | strict | 0.500 | 0.424 [0.32, 0.53] | 100% | 33.8% | 2.4% |
| Hindi (85) | loose | 0.491 | 0.388 [0.28, 0.49] | 100% | 34.4% | 2.4% |
| Hinglish (80) | strict | 0.631 | 0.525 [0.41, 0.64] | 100% | 25.9% | 1.3% |
| Hinglish (80) | loose | 0.641 | 0.550 [0.44, 0.66] | 100% | 25.6% | 1.3% |

- **Strict vs loose: no detectable difference.** Paired loose-minus-strict pass^4: English 0.0
  [0.0, 0.0], Hindi -3.5 [-8.2, 0.0], Hinglish +2.5 [-2.5, +7.5]. The default stays `strict`
  because nothing favours loose. The predicted "strict grammar forces a confident wrong date"
  effect is not visible at this size, probably because few tasks have a date to get wrong
  (most Hinglish wrong values are numbers and times, R6c).
- **Schema validity is 100%** in both (a flagged reply counts as valid; flags are 1-2%), above
  the 99% G1 target. The G0 raw runs were about 95% (old dev set).
- **Retries:** per 1,000 requests, 32-35 were retried; 16 recovered and 16 ended as flags in
  both runs; 115-116 were plain text answers with no call.
- **No accuracy gain is claimed.** The raw baseline on this dev set is R8 (next); G0 numbers
  were on the 211-task dev set and cannot be compared. The wrong-value rate (26-34% for
  Hindi/Hinglish) is untouched by grammar and repair, as expected: the grammar makes values
  well-formed, not right.
- **G1 exit:** schema-valid >= 99% (met, 100%); passthrough identical to the raw backend (met,
  gate 7 tests); the CI gates that exist at this phase (1, 2, 3, 7, 9, 10, split lock) run on
  every PR (gates 4, 5, 6 and 8 belong to Phase 2).

## R8. Raw baselines on the current dev set, and the model comparison  *in progress*

Raw condition (no gateway, no system prompt), Q4_K_M, current 250-task dev set, 4 seeds,
temperature 0.7, thinking off for Qwen. Reports `harness/reports/f1-<model>-Q4_K_M/raw`.
Decision rules: PREREG.md. Finished: Qwen3.5-4B, Granite-4.0-micro, Phi-4-mini, Llama-3.2-3B, no-imatrix Q4_K_M
(R10). Running or queued: no-imatrix Q3_K_M, Qwen3.5-0.8B, Ministral-3-3B (A2).

Per set, never pooled (pass^4 in points, mean [95% CI over tasks]; `python -m harness.breakdown`):

| Set | Language | Tasks | Qwen3.5-4B | Granite-4.0-micro |
|---|---|---|---|---|
| BFCL | English | 62 | 80.6 [71.0, 90.3] | 66.1 [54.8, 77.4] |
| BFCL | Hindi | 62 | 43.5 [30.6, 56.5] | 48.4 [35.5, 61.3] |
| BFCL | Hinglish | 57 | 71.9 [59.6, 82.5] | 63.2 [50.9, 75.4] |
| value-heavy | English | 23 | 87.0 [73.9, 100.0] | 82.6 [65.2, 95.7] |
| value-heavy | Hindi | 23 | 43.5 [21.7, 65.2] | 43.5 [26.1, 65.2] |
| value-heavy | Hinglish | 23 | 21.7 [4.3, 39.1] | 21.7 [4.3, 39.1] |

Per language over both sets (the pre-registered unit is the set; this is only for comparison
with G0): Qwen English 0.824, Hindi 0.435, Hinglish 0.575; Granite 0.706, 0.471, 0.512. Schema-valid
96.8/95.3/97.5% (Qwen) and 98.8/96.8/98.1% (Granite); wrong-value 7.6/33.2/23.7% and
14.4/35.3/30.9%; p50 latency 1.3 s (Qwen) and 0.6 s (Granite).

Qwen3.5-4B's English and Hindi numbers equal the G0 values (same tasks); Hinglish rose from
0.341 to 0.575 only because the Hinglish dev set grew from 41 to 80 tasks and changed (R6b).

### Paired gaps (pass^4, second language minus English, matched `pair_id`s)

| Model | BFCL Hinglish - En (57) | BFCL Hindi - En (62) | Value-heavy Hinglish - En (23) | Value-heavy Hindi - En (23) |
|---|---|---|---|---|
| Qwen3.5-4B | -8.8 [-19.3, +1.8] | -37.1 [-51.6, -22.6] | **-65.2 [-82.6, -43.5]** | -43.5 [-65.2, -26.1] |
| Granite-4.0-micro | -5.3 [-17.5, +5.3] | -17.7 [-32.3, -3.2] | **-60.9 [-78.3, -39.1]** | -39.1 [-60.9, -17.4] |

English BFCL pass^4 (the qualifying floor, PREREG.md >= 0.40): Qwen 0.806, Granite 0.661; both qualify.

**Preliminary reading against the pre-registered rules (not final until Phi-4-mini and Llama are in):**
- **H1 (consistency gap on natural Hinglish BFCL):** both qualifying models so far have a CI
  that **includes 0**. The rule says "does not stand" once two qualifying models include 0
  (with at least three qualifying models). The earlier -12.3 [-22.8, -1.8] came from Qwen with
  the gateway on; with the gateway off it is -8.8 [-19.3, +1.8]. Whether the rule can be applied
  depends on a third model qualifying.
- **H1b (spoken-form value gap, value-heavy):** the CI excludes 0 for both models, by a wide
  margin (-61 to -65 points). This part stands so far.
- The Hindi BFCL gap differs a lot by model (-37 vs -18); its explanation is H2 (pending).

### R9. Hindi diagnostic, field-aware rescoring and the Qwen-vs-Granite comparison (2026-10-30, exploratory)

**Status: exploratory.** Rescoring uses the pre-registered rules with the provisional tau = 0.80
and **no human audit yet**, so by PREREG.md none of this supports a claim. Rule amendment A1
(transliteration across scripts only) was made before these numbers were used; earlier rescored
numbers that were looser on same-script names are superseded.

**1. Where the Hindi string mismatches come from** (BFCL-Hi, single-call tasks, all seeds,
classified by the field classes in `harness/rescore.py`):

| Kind | Qwen3.5-4B | Granite-4.0-micro |
|---|---|---|
| Devanagari kept, free text | 38 | 33 |
| Devanagari kept, identifier | 5 | 5 |
| Devanagari kept, name | 1 | 8 |
| other mismatch (Latin), identifier | 7 | 14 |
| other mismatch (Latin), name | 15 | 14 |
| other mismatch (Latin), free text | 0 | 3 |
| **total string mismatches** | 66 | 77 |
| **share: Devanagari kept in free text** | **58%** | **43%** |

Qwen's share is higher, but not clearly: 38/66 vs 33/77 gives chi-square 3.08 (below 3.84), and
trials of the same task are not independent, so the real uncertainty is larger. Qwen makes fewer
mismatches overall; Granite makes more Latin-script errors (identifiers 14, names 14).

**2. Field-aware rescored pass^4** (points; set never pooled):

| Set | Language | Qwen raw to rescored | Granite raw to rescored | Rescored minus raw (both models) |
|---|---|---|---|---|
| BFCL | English | 80.6 to 82.3 | 66.1 to 67.7 | +1.6 [0.0, +4.8] |
| BFCL | Hindi | 43.5 to 50.0 | 48.4 to 54.8 | **+6.5 [+1.6, +12.9]** |
| BFCL | Hinglish | 71.9 to 73.7 | 63.2 to 63.2 | +1.8 [0.0, +5.3] Qwen; 0.0 Granite |
| value-heavy | all three | unchanged | unchanged | 0.0 |

Rescoring moves 24 (Qwen) and 25 (Granite) of 1,000 trials. The Hindi BFCL gain is the same
+6.5 [+1.6, +12.9] for both models (the same 4 tasks flip).

**3. The Hindi-minus-English BFCL gap, raw vs rescored** (paired on the 62 matched pairs):

| Model | Raw | Rescored | Share of gap that remains |
|---|---|---|---|
| Qwen3.5-4B | -37.1 [-51.6, -22.6] | -32.3 [-45.2, -19.4] | 87% |
| Granite-4.0-micro | -17.7 [-32.3, -3.2] | -12.9 [-27.4, +1.6] | 73% |

Against H2: "largely a scoring artifact" needs <= 50% remaining on at least two qualifying models
(and a passed audit): **not met** (87% and 73%). "Persists" needs a CI excluding 0 and >= 10
points on two models: met for Qwen, not for Granite (its rescored CI includes 0). So: **partly
explained (about 13-27%), not largely**; undecided pending more models and the audit.

**4. Qwen minus Granite, paired on the same tasks** (points):

| Set | Language | Tasks | Raw | Rescored |
|---|---|---|---|---|
| BFCL | English | 62 | +14.5 [+3.2, +25.8] | +14.5 [+3.2, +25.8] |
| BFCL | Hindi | 62 | **-4.8 [-14.5, +4.8]** | **-4.8 [-14.5, +4.8]** |
| BFCL | Hinglish | 57 | +8.8 [-3.5, +21.1] | +10.5 [-1.8, +22.8] |
| value-heavy | English / Hindi / Hinglish | 23 | +4.3 / 0.0 / 0.0 (CIs +-9 to +-20) | same |

On Hindi, Granite is nominally ahead of Qwen (the reverse of English), but the interval
includes 0 and **rescoring does not change it**: the sign is the same and the CI still includes
zero. **No ranking flip on these two models** (H3 not met, and the audit is not done). Phi-4-mini
and Llama will show whether any ordering change appears.

### R10. The other raw runs: Phi-4-mini, Llama-3.2-3B, no-imatrix Qwen Q4_K_M (2026-10-30)

Same protocol. pass^4 per set in points (CI over tasks in `harness.breakdown`/`compare`):

| Set | Language | Tasks | Qwen 4B (unsloth Q4) | Granite | Phi-4-mini | Llama-3.2-3B | Qwen 4B, our no-imatrix Q4 |
|---|---|---|---|---|---|---|---|
| BFCL | English | 62 | 80.6 | 66.1 | 14.5 | 30.6 | 66.1 |
| BFCL | Hindi | 62 | 43.5 | 48.4 | 14.5 | 14.5 | 37.1 |
| BFCL | Hinglish | 57 | 71.9 | 63.2 | 10.5 | 31.6 | 61.4 |
| value-heavy | English | 23 | 87.0 | 82.6 | 8.7 | 17.4 | 87.0 |
| value-heavy | Hindi | 23 | 43.5 | 43.5 | 8.7 | 4.3 | 47.8 |
| value-heavy | Hinglish | 23 | 21.7 | 21.7 | 8.7 | 0.0 | 13.0 |

- **Phi-4-mini: setup failure, not a result.** It made **0 tool calls in 880 trials that expected
  one**; its "correct" trials are the 120 where no call was right. Its embedded chat template takes
  tools as a field on the system message and never sees OpenAI-style `tools`. Excluded as
  non-qualifying (PREREG A2). Schema-valid reads 100% only because it never calls anything.
- **Llama-3.2-3B** is below the pre-registered floor (English BFCL pass^4 0.33 < 0.40): only 45% of
  its calls are schema-valid, as in G0.
- **Qualifying families so far: 2 (Qwen3.5-4B, Granite-4.0-micro).** The no-imatrix Qwen is the same
  family. Ministral-3-3B-Instruct-2512 was added as the third family by amendment A2 and is queued.

**H1 / H1b on all five models** (paired pass^4 difference, second language minus English):

| Model | English BFCL floor | BFCL Hinglish - English (57) | CI excludes 0? | Value-heavy Hinglish - English (23) |
|---|---|---|---|---|
| Qwen3.5-4B | 0.807 (qualifies) | -8.8 [-19.3, +1.8] | no | -65.2 [-82.6, -43.5] |
| Granite-4.0-micro | 0.684 (qualifies) | -5.3 [-17.5, +5.3] | no | -60.9 [-78.3, -39.1] |
| Qwen no-imatrix Q4 | 0.649 (same family) | -3.5 [-15.8, +8.8] | no | -73.9 [-91.3, -56.5] |
| Llama-3.2-3B | 0.333 (below floor) | -1.8 [-10.5, +7.0] | no | -17.4 [-34.8, -4.3] |
| Phi-4-mini | 0.105 (below floor) | 0.0 (no calls) | n/a | n/a |

Reading against the pre-registered rules: **H1 would be "does not stand"** (two qualifying
families both include 0) but needs three qualifying models, so it is **inconclusive until
Ministral is in**. **H1b (spoken-form values) stands** for every model that can call tools at all
(Llama's is smaller because it is weak everywhere).

**Compression, exploratory (Qwen3.5-4B Q4_K_M, no imatrix minus the unsloth imatrix file), paired
pass^4:** BFCL English **-14.5 [-24.2, -6.5]**, Hindi -6.5 [-14.5, +1.6], Hinglish -10.5 [-22.8,
0.0]; value-heavy English 0.0, Hindi +4.3 [-8.7, +17.4], Hinglish -8.7 [-21.7, 0.0]. pass@1 is
nearly unchanged (English 0.826 vs 0.856), so the loss is **consistency**, in English as much as
in Hindi. Dropping the imatrix at the same bit width costs more than going from 8-bit to 4-bit
did at G0. H4 itself (Q3 vs this Q4) waits for the Q3_K_M run.

### R11. Pre-registered verdicts (2026-10-30)

All eight raw runs are complete (Qwen3.5-4B, Granite-4.0-micro, Ministral-3-3B, Llama-3.2-3B,
Phi-4-mini, Qwen no-imatrix Q4_K_M and Q3_K_M, Qwen3.5-0.8B), dev set, 4 seeds. Three independent
families qualify (English BFCL pass^4 >= 0.40): Qwen3.5-4B 0.807, Granite-4.0-micro 0.684,
Ministral-3-3B 0.597. Rescored numbers below are exploratory until the human audit exists.

Ministral-3-3B (new), pass^4 per set: BFCL English 59.7 [48, 73], Hindi 16.1 [8, 26], Hinglish 52.6
[40, 65]; value-heavy English 78.3 [61, 96], Hindi 8.7 [0, 22], Hinglish 26.1 [9, 43]. It calls a tool
in 85% of the trials that need one; schema-valid 98.6%.

| Hypothesis | Rule (PREREG.md) | Result | Verdict |
|---|---|---|---|
| **H1** natural-Hinglish consistency gap | CI of BFCL Hinglish minus English excludes 0 on >= 2 of 3 qualifying | Qwen -8.8 [-19.3, +1.8]; Granite -5.3 [-17.5, +5.3]; Ministral -7.0 [-19.3, +5.3]: all three include 0 | **Does not stand** |
| **H1b** spoken-value gap (value-heavy, 23 scenarios) | same rule | Qwen -65.2 [-82.6, -43.5]; Granite -60.9 [-78.3, -39.1]; Ministral -52.2 [-73.9, -30.4]: all three exclude 0 | **Stands** |
| **H2** Hindi gap is an answer-key artifact | <= 50% of the gap remains on >= 2 models, audit passed | 87% (Qwen), 73% (Granite), 104% (Ministral) remain | **Not met** (and the audit is not done) |
| H2 alternative: gap persists | CI excludes 0 and >= 10 points on >= 2 models, after rescoring | Qwen -32.3 [-45.2, -19.4] yes; Ministral -45.2 [-58.1, -32.3] yes; Granite -12.9 [-27.4, +1.6] no | Persists on 2 of 3 (exploratory) |
| **H3** ranking change under rescoring | a pairwise flip with the rescored CI excluding 0, audit passed | Hindi order is the same before and after: Granite 48.4 / 54.8, Qwen 43.5 / 50.0, Ministral 16.1 / 16.1; Qwen minus Granite -4.8 [-14.5, +4.8] in both | **Not met** |
| **H4** compression hurts Hindi/Hinglish more at Q3 | CI of (D_lang - D_en) excludes 0, positive, >= 5 points | D_en +2.4, D_hi +3.5, D_hinglish -6.2; D_hinglish - D_en -8.6 [-22.0, +4.6]; D_hi - D_en +1.2 [-10.6, +12.9] | **C1 not supported at Q3** (one model) |
| H5 0.8B (descriptive) | no hypothesis | BFCL English 35.5, Hindi 12.9, Hinglish 15.8; value-heavy English 43.5, Hindi 4.3, Hinglish 13.0; calls a tool in 71% of needed trials; schema-valid 97.4% | usable but weak |

Notes:
- **H4 detail** (our no-imatrix Qwen3.5-4B, Q3_K_M minus Q4_K_M, pass^4 per set): BFCL English -3.2
  [-14.5, +8.1], Hindi -4.8 [-16.1, +6.5], Hinglish +5.3 [-8.8, +19.3]; value-heavy English 0.0, Hindi
  0.0 [-13.0, +13.0], Hinglish +8.7 [0.0, +21.7]. Going from Q4 to Q3 without an imatrix costs
  almost nothing in any language here, while dropping the imatrix at Q4 cost 14.5 points of
  English BFCL (R10). Calibration, not bit width, is what matters at this scale (one model; an
  imatrix-vs-no-imatrix pair at Q3 was not run).
- **H2/H3** numbers use tau = 0.80 (provisional) and amendment A1; the audit sheet is the next
  step before any of them can support a claim.
- **Ministral's Hindi collapse** (BFCL Hindi 16.1 against 59.7 in English) is the largest
  Hindi gap of the three. Not diagnosed.

### R12. H7: does a prompt close the spoken-value gap? (2026-10-31)

Worked-conversion prompt (`harness/prompts/worked_conversions.txt`: the strong prompt plus a table
of dedh / dhai / sava / saade / paune, lakh / crore, kal / parson by tense) against the raw model,
Q4_K_M, dev set, 4 seeds. Value-heavy (23 scenarios per language) and BFCL English (62) only
(PREREG A4). **The worked prompt overlaps the dev traps by design, so these numbers are an
upper bound and circular; they cannot support a claim about a canonicalizer.** Reports
`harness/reports/h67-<model>-worked`.

| Model | Set | Raw pass^4 | Worked prompt | Paired change |
|---|---|---|---|---|
| Qwen3.5-4B | value-heavy Hinglish | 21.7 | 39.1 | **+17.4 [+4.3, +34.8]** |
| Qwen3.5-4B | value-heavy Hindi | 43.5 | 52.2 | +8.7 [0.0, +21.7] |
| Qwen3.5-4B | value-heavy English | 87.0 | 87.0 | 0.0 [-13.0, +13.0] |
| Qwen3.5-4B | BFCL English | 80.6 | 77.4 | -3.2 [-9.7, +3.2] |
| Granite-4.0-micro | value-heavy Hinglish | 21.7 | 26.1 | +4.3 [-13.0, +21.7] |
| Granite-4.0-micro | value-heavy Hindi | 43.5 | 39.1 | -4.3 [-13.0, 0.0] |
| Granite-4.0-micro | value-heavy English | 82.6 | 78.3 | -4.3 [-17.4, +8.7] |
| Granite-4.0-micro | BFCL English | 66.1 | 56.5 | **-9.7 [-17.7, -3.2]** |
| Ministral-3-3B | value-heavy Hinglish | 26.1 | 30.4 | +4.3 [-13.0, +21.7] |
| Ministral-3-3B | value-heavy Hindi | 8.7 | 8.7 | 0.0 [-17.4, +17.4] |
| Ministral-3-3B | value-heavy English | 78.3 | 91.3 | +13.0 [-4.3, +30.4] |
| Ministral-3-3B | BFCL English | 59.7 | 53.2 | -6.5 [-14.5, +1.6] |

Share of the raw Hinglish-vs-English value-heavy gap recovered: **Qwen 27%** (gap 65.2 points),
**Granite 7%** (60.9), **Ministral 8%** (52.2).

**Verdict (pre-registered rule: recovers >= 50% with the CI excluding 0 on >= 2 of 3 models, and
BFCL English not regressing past -5): not met on every count.** Only Qwen's gain has a CI excluding
0, and it recovers about a quarter. Even this ceiling leaves 61-73 points of the gap, and the
prompt costs English BFCL 3-10 points (Granite's regression is clear). So **H1b is not a prompting
problem for 3-4B models**; the canonicalizer's potential value is the full gap minus whatever
translate-first achieves (H6, pending), not a small residual. Caveat: the prompt is one wording;
a better prompt or few-shot examples inside the conversation were not tried.

### R13. H6: script control and translate-first (2026-10-31)

Lean plan (PREREG A4): script control on Qwen3.5-4B and Ministral-3-3B, translate-first on Qwen
only, so by the pre-registered "2 of 3 models" rule **these are descriptive, not decisions**.
Dev set, Q4_K_M, 4 seeds, paired pass^4 against the same model's raw Devanagari/Hinglish run.
Reports `harness/reports/h67-<model>-{roman,translate}`.

**Script control** (`hi-roman`: Devanagari spans deterministically romanized, e.g. "mera ordar kal
tak bhej do"; `harness/romanize.py`). If Hindi were a script or tokenization problem, Roman script
should help:

| Model | Set | Hindi | Romanized | Change | Gap to English closed |
|---|---|---|---|---|---|
| Qwen3.5-4B | BFCL-Hi (62) | 43.5 | 24.2 | **-19.4 [-30.6, -8.1]** | -52% |
| Qwen3.5-4B | value-heavy Hindi (23) | 43.5 | 17.4 | **-26.1 [-43.5, -8.7]** | -60% |
| Ministral-3-3B | BFCL-Hi (62) | 16.1 | 17.7 | +1.6 [-6.5, +9.7] | 4% |
| Ministral-3-3B | value-heavy Hindi (23) | 8.7 | 17.4 | +8.7 [-13.0, +30.4] | 12% |

Romanizing makes Qwen **much worse** and leaves Ministral unchanged. The share of call-needing
BFCL-Hi trials with **no tool call** rises (Qwen 10% to 25%, Ministral 34% to 47%). So the Hindi gap
is **not a script or tokenization problem** for these models; Devanagari is the better input.
Caveat: my romanization is a heuristic with unnatural spellings ("ordar", "sarhe"), so Roman text
is also further from natural Hinglish than real chat text; a real Hinglish rewrite of the same
tasks (the Hinglish set) is the fairer Roman-script comparison.

**Translate-first** (same Qwen model translates the Hindi or Hinglish turn to English at
temperature 0, then makes the call on the translation):

| Set | Raw | Translate-first | Change | Gap closed |
|---|---|---|---|---|
| BFCL-Hi (62) | 43.5 | 53.2 | +9.7 [0.0, +19.4] | 26% |
| value-heavy Hindi (23) | 43.5 | 60.9 | **+17.4 [+4.3, +34.8]** | 40% |
| value-heavy **Hinglish** (23) | 21.7 | 26.1 | +4.3 [-8.7, +17.4] | **7%** |

Translate-first helps Hindi somewhat (no-tool-call share on BFCL-Hi falls from 10% to 3%) but
closes **26-40%** of the Hindi gap, not most, and **7%** of the spoken-value gap: translating
"dedh kilo" with the same small model does not turn it into 1.5. It also doubles the calls per
request. (The translation is made by the model under test; a stronger translator was not tried.)

**Ministral's Hindi collapse** is therefore about the Hindi *language* prompt, not Devanagari and not
a parser: it persists in Roman script, has zero parse failures (R10 diagnosis), and the no-call
share is the same order whether or not the text is Devanagari.

**For the canonicalizer:** neither a prompt (R12: 7-27%) nor a translate-first stage (7%) fixes
spoken-form values on these models. That is the gap a deterministic layer targets.

### R14. H8: calibration versus tensor allocation (Qwen3.5-4B Q4_K_M, 2026-10-31)

All arms built by us from the BF16 file at one llama.cpp commit (`scripts/make_h8_arms.sh`), full
dev set, 4 seeds, raw scoring. Calibration texts (80 chunks of 512 tokens, ~42k tokens each,
`scripts/make_calibration.py`): English = English Wikipedia paragraphs; Indic = Hindi Wikipedia,
half Devanagari, half romanized with `harness/romanize.py`. No task text. Reports
`harness/reports/f1-qwen3.5-4b-h8-*`.

pass^4 in points:

| Set | A0 no imatrix | A1 English imatrix | A2 Indic imatrix | A3 unsloth tensor types, no imatrix | unsloth Q4_K_M |
|---|---|---|---|---|---|
| BFCL English (62) | 66.1 | 71.0 | 74.2 | 72.6 | 80.6 |
| BFCL Hindi (62) | 37.1 | 35.5 | 37.1 | 35.5 | 43.5 |
| BFCL Hinglish (57) | 61.4 | 63.2 | 70.2 | 59.6 | 71.9 |
| value-heavy English (23) | 87.0 | 82.6 | 78.3 | 82.6 | 87.0 |
| value-heavy Hindi (23) | 47.8 | 39.1 | 39.1 | 43.5 | 43.5 |
| value-heavy Hinglish (23) | 13.0 | 21.7 | 21.7 | 21.7 | 21.7 |

Paired differences (points; CI over tasks):

| Contrast | BFCL English | BFCL Hindi | BFCL Hinglish | Value-heavy Hinglish |
|---|---|---|---|---|
| **calibration**: A1 - A0 | +4.8 [-4.8, +16.1] | -1.6 [-9.7, +6.5] | +1.8 [-7.0, +10.5] | +8.7 [0.0, +21.7] |
| **allocation**: A3 - A0 | +6.5 [-1.6, +16.1] | -1.6 [-6.5, +3.2] | -1.8 [-8.8, +5.3] | +8.7 [0.0, +21.7] |
| **Indic vs English imatrix**: A2 - A1 | +3.2 [-3.2, +9.7] | +1.6 [-4.8, +8.1] | **+7.0 [-1.8, +17.5]** | 0.0 [-13.0, +13.0] |
| remainder: unsloth - A3 | +8.1 [0.0, +16.1] | +8.1 [0.0, +16.1] | **+12.3 [+1.8, +22.8]** | 0.0 [-13.0, +13.0] |
| total: unsloth - A0 | **+14.5 [+6.5, +24.2]** | +6.5 [-1.6, +14.5] | +10.5 [0.0, +22.8] | +8.7 [0.0, +21.7] |

**Verdicts (pre-registered, PREREG A3; one model, so the same caveat as C1):**
- **Calibration matters** (A1 - A0 excludes 0 on BFCL English): **not shown** (+4.8, CI includes 0).
- **Allocation matters** (A3 - A0 excludes 0): **not shown** (+6.5, CI includes 0).
- **Indic calibration helps** (A2 - A1 >= +5 on BFCL Hindi, BFCL Hinglish or value-heavy Hinglish
  with the CI excluding 0, English not worse by more than 3): **not met**. BFCL Hinglish gains +7.0
  but the interval includes 0 (-1.8); BFCL Hindi +1.6; value-heavy Hinglish 0.0.
- What is established: the **total** unsloth effect on BFCL English is +14.5 [+6.5, +24.2]. Allocation
  alone (+6.5) and an English imatrix alone (+4.8) each explain about a third to a half of it and
  neither is individually significant; unsloth over our allocation-matched no-imatrix arm adds
  +8.1 [0.0, +16.1]. They look roughly additive, but with 62 tasks a CI is about +-10 points, so
  this is **under-powered to separate them**.
- So the earlier statement that a "14.5-point swing from calibration alone" could be an Indic
  calibration result is **not supported**: calibration alone is about +5 and not significant, and the
  Indic-specific part is a non-significant +3 to +7. A larger task set or more seeds would be needed.

### R15. Time and date parsers on MASSIVE hi-IN (2026-10-31)

Parsers: `canon/times.py`, `canon/dates.py` (+ numbers and the lexicons). Evaluation:
`scripts/eval_massive.py`, 16,521 Hindi voice-assistant commands (Devanagari, CC BY 4.0) with the
English parallel as independent gold. **Method:** developed against the `train` partition, checked on
`dev`, then frozen and run **once** on `test`. `dev` is not pristine (a few variants such as ऐ. एम. were
added after reading its misses); `test` was not looked at before the freeze. The word lists and
direction cues are AI-written (not native-reviewed); the tense cues were chosen using `train` counts.
Only a domain of calendar, alarm, weather and reminder commands is covered; there is no payments or
delivery text here.

**"kal" (tomorrow or yesterday)**, the tense resolver with no field information (reference date fixed):

| Partition | Utterances | Yesterday | Always-tomorrow accuracy | Decided (conf >= 0.6) | Accuracy when decided |
|---|---|---|---|---|---|
| train | 283 | 34 | 88.0% | 121 (42.8%) | 94.2% (114/121) |
| dev | 58 | 4 | 93.1% | 32 (55.2%) | 96.9% (31/32) |
| **test (once)** | 69 | 5 | 92.8% | 35 (50.7%) | **97.1% (34/35)** |

Pooled over all three: 410 utterances, 43 "yesterday". A rule that always answers "tomorrow" is wrong
on all 43 (10.5%). The resolver is wrong on **10 (2.4%)**, flags **222 (54%)** for clarification
(no tense cue in the sentence), and is right on 178. For the "yesterday" cases specifically it gets
19 right, flags 18 and gets 6 wrong. On the held-out test partition the gain over the baseline when it
decides is 97.1% against 92.8%, but with 35 decided utterances (one error against about 2.5 expected)
that difference is **not statistically established**.

What this shows and what it does not:
- Silent wrong-direction errors fall from 10.5% to 2.4% **at the cost of asking about half the time**.
  That is only a good trade where a wrong date is expensive. With a tool field that fixes the direction
  (a delivery date is future, a statement's end date past) the field resolves most of the flagged cases
  without asking; MASSIVE has no field, so that path is untested here and is covered only by
  hand-made golden cases.
- Resultative verbs (किया, गया, दिया) are deliberately **not** past cues: in this data they describe
  *setting up* a future event ("अलार्म सेट किया है") and appeared only with "tomorrow". The remaining
  errors are of that kind ("कल के लिए मैंने क्या रिमाइंडर सेट किया था": past tense, tomorrow's event):
  a text-only rule cannot separate them, which is the case for flagging.

**Clock times** (slots with an English clock reading; gold from the English slot, e.g. "nine a. m.";
the whole utterance is parsed so a part-of-day word outside the slot counts):

| Partition | Slots | Value among the parser's readings | Confident (>= 0.9) share | Exactly right when confident |
|---|---|---|---|---|
| train | 436 | 95.2% | 83.9% | 98.6% (361/366) |
| dev | 66 | 92.4% | 75.8% | 98.0% (49/50) |
| **test (once)** | 90 | 96.7% | 76.7% | **100% (69/69)** |

A bare "paanch baje" is genuinely AM or PM; it is returned at 0.55 with both readings, so 16-24% of
slots are deliberately not confident. Misses are mostly spoken hours with no "baje" ("प्रातः दस"), and
a few spacing variants.

**Date slots:** 74-75% of MASSIVE `date` slots contain something the parser reads (today, tomorrow,
weekday, "agle ...", day-and-month, N days later); the rest are week and month phrases ("इस सप्ताह",
"इस महीने") that are not dates here. Gold values for dates other than "kal" were not checked.

**Tests:** 394 pass (237 golden cases, hypothesis properties for round trips, am/pm, period words,
offsets, weekdays, tense-cue direction, spans).

### R16. Human-typed messages: how common are spoken forms, and do the parsers cope? (2026-10-31)

Data: a private file of 224 messages (8 writers x 28 scenario cards, `docs/templates/scenario_cards.md`),
written 2026-10-31 as the writer would type to a WhatsApp bot. Only aggregates are published: no message
text and no per-person results. Gold comes from the cards, not from the writers (each card fixes the
amounts, weights, times and dates). `scripts/eval_typed.py`.

**Prevalence (what people actually type).** 80% of messages contain digits; 11% contain no number at all;
spoken-form number words (fractions such as dedh and sava, plain number words, "sau/hazaar" words) appear in
**20 of 224 (8.9%)**. "5 lakh", "1.5 crore", "12 hazaar" are written as digits plus the word. It is
**highly writer-dependent**: one writer (who mixes Devanagari and Roman) used them in 12 of 28 messages; the
other seven in 0, 0, 0, 1, 1, 2 and 4 of 28. This matches the open-data counts (OPEN_DATA.md): in typed Roman
Hinglish, digits dominate.

**Parsers against the cards (development numbers; see the caveat).** First pass, then after fixing the gaps
the messages exposed (English date words "tomorrow / tonight / yesterday / day after tomorrow", "this
Friday", bare ordinals "28th" and "3rd ko", "half litre", English number words "three hundred seventy
five", "5L" as 5 lakh, "1 Oct" resolving to the nearest year, and a sole number in an amount field counting
as strong evidence). Share of the values the cards require that the parser found:

| Type (expected values) | First pass: found | After the fixes: sure (>= 0.9) | moderate (0.6-0.9) | would ask (< 0.6) | missed |
|---|---|---|---|---|---|
| Amounts (85) | 95% (25% sure) | 74.1% | 21.2% | 0% | 4.7% |
| Quantities (48) | 87.5% | 95.8% | 0% | 0% | 4.2% |
| Dates (119) | 65.5% | 42.0% | 51.3% | 0% | 6.7% |
| Clock times (47) | 91.5% | 74.5% | 2.1% | 8.5% (+6.4% two readings offered) | 8.5% |

"Moderate" means the parser is right but only at 0.6-0.9 (typically "kal"/"parso" fixed by the field alone,
or a day of the month with an assumed month): a wrong value would trigger a guided retry, a correct one
passes. Dates never reach the asking tier here because the field hints (delivery, due, statement) fix the
direction; **without a field, "kal"/"parso" ask** (R15). Clock times are the only type that asks (a bare
"paanch baje" is AM or PM). Confident-but-not-on-the-card outputs: 3 amounts, 2 dates (10 quantities are
packets and similar that the cards do not list).

**Caveats.** (1) I read this data's misses to fix the parsers, so these are **development numbers, not a
held-out result**; a fresh batch from new writers is still needed. (2) Writers saw cards that give values as
digits, which may push them toward digits. (3) Some writers had also reviewed the value-heavy set, so this is
not a fully naive pool. (4) All dates assume the message date 2026-10-31 (a Saturday).

**Process note.** The H9 experiment was running from the same working tree while I changed the parsers. Its
gateways load code at start, so the `off` control and the Qwen `annotate` run (started 14:14 and 14:28)
used the pre-registered parsers; the tree was then frozen at the pre-registered commit (`ef40312`) for the
remaining modes and development moved to a separate worktree. These improvements are **not part of H9**.

### R17. Held-out typed messages from new writers (2026-10-31, scored once)

Data: a second private file of 196 messages from 7 **new** writers (none from the first batch), all 28
cards, none empty. Gold from the cards as in R16. **Scored once** with the parsers frozen at `6debbae`
(main after the typed-text fixes), aggregate output only; **no message was read**, so the file stays
usable as a held-out check. Any parser change made after seeing this score makes it development data
again.

| Type (expected values) | Sure (>= 0.9) | Moderate (0.6-0.9) | Would ask (< 0.6) | Two readings offered | Missed | Batch 1 (development): sure / missed |
|---|---|---|---|---|---|---|
| Amounts (77) | 81.8% | 18.2% | 0% | 0% | **0%** | 74.1% / 4.7% |
| Quantities (42) | 90.5% | 0% | 0% | 0% | 9.5% | 95.8% / 4.2% |
| Dates (105) | 46.7% | 45.7% | 0% | 0% | 7.6% | 42.0% / 6.7% |
| Clock times (42) | 78.6% | 2.4% | 7.1% | 4.8% | 7.1% | 74.5% / 8.5% |

The parsers find 90-100% of the values the cards require, close to their development numbers, so the fixes
did not simply memorize the first batch. The share of values the parser is sure about is similar or higher.

**Prevalence again.** Digits appear in 94% of messages (80% in batch 1); spoken-form number words in 17 of
196 (8.7%, batch 1: 8.9%); Devanagari script in 30% of messages (batch 1: 12%). Again it depends on the
writer: one writer used spoken forms in 11 of 28 messages, the other six in 0, 0, 1, 1, 1 and 3. Across both
batches (420 messages, 15 writers) spoken-form numbers are about 9% of typed messages and come mostly from
two writers.

Caveats: card-driven writing (values given as digits), 7 writers, one date and weekday, and the gold only
covers amounts, quantities, dates and times. This says the parsers read what people type; it does not show
that the models make fewer mistakes with them (that is H9).

### R19. H9: does the normalizer close the spoken-value gap? (2026-10-31, pre-registered in A5)

Qwen3.5-4B, Granite-4.0-micro, Ministral-3-3B (Q4_K_M), dev set, 4 seeds, temperature 0.7, through the
gateway with grammar tightening off and the guided retry on, reference date 2026-10-24. Modes: `off` (control),
`annotate` (parsed values written into the user's turn), `verify` (the model's arguments checked against the
turn: repair at >= 0.9, retry at 0.6-0.9, flag below 0.6), `both` (primary). Tasks: value-heavy (69) and BFCL
English (62, regression check). Parsers at commit `ef40312` (the pre-registered state; the later chat and typed-text
fixes are not in these runs). Reports `harness/reports/h9-<model>-<mode>` (raw gateway responses omitted).

pass^4 in points, value-heavy Hinglish (23 scenarios), paired change over `off`:

| Model | off | annotate | verify | **both** | Gap (en - Hinglish, off) | `both` recovers |
|---|---|---|---|---|---|---|
| Qwen3.5-4B | 21.7 | 78.3 (+56.5 [+34.8, +78.3]) | 43.5 (+21.7 [+4.3, +39.1]) | **78.3 (+56.5 [+34.8, +78.3])** | 65.2 | **87%** |
| Granite-4.0-micro | 21.7 | 87.0 (+65.2 [+43.5, +82.6]) | 52.2 (+30.4 [+13.0, +52.2]) | **91.3 (+69.6 [+52.2, +87.0])** | 60.9 | **114%** |
| Ministral-3-3B | 26.1 | 78.3 (+52.2 [+30.4, +73.9]) | 52.2 (+26.1 [+8.7, +43.5]) | **78.3 (+52.2 [+30.4, +73.9])** | 52.2 | **100%** |

Value-heavy Hindi, `off` to `both`: Qwen 43.5 to 91.3, Granite 43.5 to 82.6, Ministral 8.7 to 17.4 (+8.7, CI includes 0).
The wrong-value rate on value-heavy Hinglish falls from 0.52 / 0.62 / 0.54 to **0.01 / 0.00 / 0.08**, and on
Hindi from 0.42 / 0.37 / 0.34 to 0.00 / 0.04 / 0.00.

The cost, English:

| Model | VH English off to both | BFCL English off to both (paired change) | English flag rate off to both |
|---|---|---|---|
| Qwen3.5-4B | 87.0 to 78.3 | 79.0 to 74.2 (-4.8 [-11.3, 0.0]) | 1% to 3% |
| Granite-4.0-micro | 82.6 to 73.9 | 66.1 to 61.3 (-4.8 [-11.3, 0.0]) | 1% to 4% |
| Ministral-3-3B | 78.3 to 69.6 | 59.7 to 58.1 (-1.6 [-8.1, +3.2]) | 2% to 8% |

**Verdict against the pre-registered rule (primary mode `both`; recovers >= 50% of the gap with the CI excluding 0 on
>= 2 of 3 models, and BFCL English CI lower bound above -5): the gain clause is met on 3 of 3 models; the English
clause fails on 3 of 3 (lower bounds -11.3, -11.3, -8.1). So H9 as written does not hold.** Two things to say plainly:
- The English clause is nearly unsatisfiable at this size: with 62 English tasks a paired CI is about +-8 points
  wide, so it can only pass when the true change is positive. The point estimates (-1.6 to -4.8) are small
  and the intervals reach 0, but the rule is the rule. The same clause was used for H7.
- The cost is mostly questions, not wrong answers. A flagged reply counts as a failure here unless the task is a
  clarify task, so the extra asks ("is that AM or PM?", "kal: tomorrow or yesterday?") lower the score
  even where asking is the right behaviour.

**Ablation (reported, not a pre-registered test).** `annotate` alone (no checking) recovers 87% / 107% / 100%
of the gap with BFCL English at -1.6 [-4.8, 0.0] (Qwen), -1.6 [-4.8, 0.0] (Granite) and -3.2 [-8.1, 0.0]
(Ministral). It satisfies every clause of the rule on **2 of 3** models (Qwen, Granite) but was not the primary
mode, so this is a lead for the held-out set, not a result. `verify` alone recovers 33% / 50% / 50% and costs
English the most: its value is the guarantee (it removes wrong values, repairs numbers the model got wrong,
asks when ambiguous), not accuracy. Compared with the other fixes for the same gap: the worked prompt recovered
7-27% (R12) and translate-first 7% (R13); annotation recovers 87-107%.

**Caveats that matter.** (1) Circular: the value-heavy dev set and the lexicons share an author and the traps are
known to the parsers, so these are optimistic dev numbers, not evidence. The card-driven typed batches (R16, R17)
and an independent held-out value-heavy set are what test generalization. (2) 23 scenarios per language, wide
intervals. (3) Ministral on Hindi is poor either way. (4) Gold counts a clarification as a miss, so flag-heavy
modes are penalized. (5) One run of each mode, four seeds.

### Gateway (grammar + retry) vs raw, Qwen3.5-4B, paired pass^4 (exploratory)

| Condition minus raw | English | Hindi | Hinglish |
|---|---|---|---|
| gateway, strict date grammar | -3.5 [-8.2, 0.0] | -1.2 [-5.9, +3.5] | -5.0 [-11.3, 0.0] |
| gateway, loose date grammar | -3.5 [-8.2, 0.0] | -4.7 [-10.6, 0.0] | -2.5 [-10.0, +3.7] |

**Schema tightening, validation and one retry do not improve accuracy; the point estimates are
slightly negative in every cell** (all intervals touch 0). They raise schema validity (about 96%
to 100%) without fixing wrong values, and may cost a few points. This is the "grammar
constraints hurt" risk in the brief's risk table. Possible causes (untested): the `maxLength`
cap and inferred enums constraining generation, and the retry note sometimes steering the model
away from a correct first call. The right response is to isolate the pieces in the Phase 2
ablations, not to claim a gain from grammar.


## R20. H10 (A6): the normalizer on held-out human-typed tasks (2026-10-31)

189 held-out tasks from new writers (never read by the author), 4 seeds, temperature 0.7, grammar off, retry on,
parsers frozen at `00ddf37`. Paired pass^4 against `off`, bootstrap CI over tasks. Aggregates only; the task text
and per-writer results stay private.

| Model | off pass^4 | annotate - off | both - off | wrong value off / annotate / both | flag rate both |
|---|---|---|---|---|---|
| Qwen3.5-4B | 0.466 | +22.2 [+16.4, +28.6] | +21.7 [+14.3, +29.1] | 23.1% / 13.5% / 6.6% | 6.7% |
| Granite-4.0-micro | 0.471 | +19.0 [+13.2, +24.9] | +28.0 [+20.1, +36.5] | 41.8% / 26.9% / 9.4% | 7.9% |
| Ministral-3-3B | 0.397 | +16.4 [+10.6, +22.8] | +11.6 [+5.3, +18.0] | 33.7% / 17.9% / 7.3% | 18.8% |

**A6 rule: helps** (annotate CI excludes 0 from above on 3 of 3 models). The stated expectation, "no detectable
effect", was wrong.

How far to read it:
- The effect is **not** only spoken-form numbers. Spoken-form numbers are ~9% of these messages, yet the gain is
  16-22 points, so most of it comes from dates, clock times and unit/amount values that the annotation resolves
  (AM/PM, "kal", "baje"). I did not run the spoken-form-only subset; it would need reading the text.
- The tasks are card-driven: every message was written to contain a value the tools need. Real chat is far
  sparser in such values (R19-era audit: spoken-form numbers 0.4% of real messages). This is the gain **when a
  message carries a value**, not an average over everyday talk.
- Parsers and lexicons were tuned on batch 1 (dev) with the same scenario cards, so the held-out writers are new
  but the task design is shared. Optimistic by that much, unquantified.
- `both` beats `annotate` on Granite, ties on Qwen, loses on Ministral (it asks on 18.8% of calls). `both` cuts
  wrong values to 7-9% on all three, at the cost of flags. Which mode to ship is an application choice (ask vs
  guess), not a result.
- Not yet measured: spoken input through ASR, which is the product's actual premise.


## R21. The one test-split run (A7, 2026-11-06)

Test split, 251 tasks (value-heavy 81, BFCL English 87, BFCL Hinglish 83), three models, Q4_K_M, 4 seeds,
temperature 0.7, gateway with grammar off and retry on, parsers frozen at `beb6aa8`. Paired pass^4 against `off`,
points, 95% CI over tasks.

| Set | Arm | Qwen3.5-4B | Granite-4.0-micro | Ministral-3-3B |
|---|---|---|---|---|
| value-heavy (81) | annotate | +21.0 [+12.3, +30.9] | +28.4 [+18.5, +38.3] | +16.0 [+7.4, +25.9] |
| value-heavy (81) | both | +24.7 [+14.8, +35.8] | +44.4 [+33.3, +55.6] | +17.3 [+8.6, +27.2] |
| value-heavy Hinglish (27) | annotate | +37.0 [+18.5, +55.6] | +40.7 [+22.2, +59.3] | +37.0 [+18.5, +55.6] |
| value-heavy Hinglish (27) | both | +44.4 [+25.9, +63.0] | +59.3 [+40.7, +77.8] | +40.7 [+22.2, +59.3] |
| BFCL English (87) | annotate | -3.4 [-9.2, +1.1] | -3.4 [-8.0, +0.0] | +0.0 [-6.9, +6.9] |
| BFCL English (87) | both | -5.7 [-12.6, +1.1] | -5.7 [-11.5, +0.0] | +0.0 [-6.9, +6.9] |
| BFCL Hinglish (83) | annotate | -3.6 [-9.6, +1.2] | +0.0 [-3.6, +3.6] | +2.4 [-2.4, +7.2] |
| BFCL Hinglish (83) | both | -3.6 [-9.6, +2.4] | +1.2 [-2.4, +4.8] | +0.0 [-4.8, +4.8] |
| Hinglish pooled (110) | annotate | +6.4 [+0.0, +13.6] | +10.0 [+4.5, +16.4] | +10.9 [+4.5, +17.3] |
| Hinglish pooled (110) | both | +8.2 [+0.0, +16.4] | +15.5 [+8.2, +22.7] | +10.0 [+3.6, +17.3] |

Qwen worked-conversion prompt minus `off`: value-heavy +6.2 [-1.2, +13.6], BFCL English +4.6 [-4.6, +12.6],
Hinglish pooled +0.9 [-7.3, +9.1] (no effect distinguishable from zero).
Overall wrong-value rate off / annotate / both: Qwen 18.0 / 14.3 / 13.8%, Granite 33.2 / 25.9 / 19.2%,
Ministral 27.5 / 19.3 / 13.0%; flag rate of `both` 6.1 / 8.7 / 13.0%. Added canonicalizer time: p50 0.14 ms,
p95 0.23 ms (dev turns, CPU).

**Verdicts against the A7 rules**
- **T1 met.** `annotate` raises value-heavy pass^4 with the CI above 0 on 3 of 3 models (replicates H9/H10 on
  the untouched test split).
- **T2 not met.** On BFCL English the lower bounds are -9.2, -8.0, -6.9 (`annotate`) and -12.6, -11.5, -6.9
  (`both`), all below -3. The point estimates are small (0 to -5.7) and every interval includes 0 or touches it, so
  87 tasks cannot exclude a loss of several points, but the pre-registered clause is not satisfied. My A7
  expectation that `annotate` would hold or nearly hold was wrong. Ministral's estimate is exactly 0.
- **T3 not met.** Qwen, Hinglish pooled, `both` minus the better of (`off` 52.7, `worked` 53.6) is +7.3
  [-1.8, +15.5]: short of +10 and the CI includes 0. The wrong-value clause holds (21.4% to 14.3%, change -7.0
  [-13.6, -0.5]). The English clause fails as in T2.
- **T4 met.** 0.14 ms p50, far below 20 ms.

**What this means.** The normalizer clearly helps where messages carry spoken values (value-heavy Hinglish +37 to
+59 points) and wrong values fall on every model. On natural Hinglish BFCL text, which has few spoken values, it
does nothing detectable, and on English it may cost a few points, which a larger English set would be needed
to bound. The launch target of +10 points on pooled Hinglish was not met for Qwen because pooled Hinglish is mostly
BFCL text where there is little to fix. The worked prompt alone does not help here. One system suspend occurred
during the run; the runner resumed and all ten arms have 1004 trials.


## R22. Diagnosing the English regression (dev only, 2026-11-09)

A7's T2 failed on the test split. This is a post-hoc diagnosis, **not** a re-test: I read the English
tasks the test run lost to find the mechanism, so the test split cannot confirm the fix. All numbers below
are on the **dev** split (62 BFCL English tasks, 4 seeds, pass^1 mean), compared with the earlier H9 run.

**Four causes, all in vaad, none in the models**
1. `annotate` wrote `[=2026-10-24]` after "today" in turns that state their own anchor ("today is Monday April
   25th 2023"), contradicting the user, and wrote `[=21:00]` after plain English "9 pm". Fix: skip plain-English
   spans, and skip relative days when the turn contains a year.
2. The verifier "repaired" a correct year to our assumed one ("April 3rd" with no year: model said 2023, we
   overwrote it with 2026). Fix: when the turn names no year and month and day agree, agree.
3. "20th of July 2023" was read as "20th" with an assumed month; "April 5th 2023" ignored its trailing year.
   Fix: allow "of" and an ordinal suffix before the year.
4. (Guard, not the benchmark) a spoken number with no currency word ("dedh hazaar") produced no finding. The guard
   now reads back bare spoken numbers of 100 or more.

**English, mode minus `off` (pass^1 points, dev, n = 248 trials)**

| Model | `annotate` before | `annotate` after | `both` before | `both` after |
|---|---|---|---|---|
| Qwen3.5-4B | -1.6 | -0.8 | -4.8 | -2.8 |
| Granite 4.0 micro | -1.2 | +1.2 | -3.6 | +0.8 |
| Ministral 3 3B | -1.6 | -0.8 | -1.2 | -0.4 |

Value-heavy `both` is unchanged (Qwen 87.0, Granite 84.4, Ministral 77.9; `off` 55.4 / 51.4 / 52.9), and its wrong-value
rate stays 2 to 5% against 29 to 36% for `off`. `annotate` was measured in H11; the H11 `both` arms ran on partly fixed code and are superseded by H13
(`scripts/run_h12.sh`, `scripts/run_h13.sh`).

**Status.** The remaining English cost on dev is -2.8 to +0.8 points on 62 tasks, which cannot be told from zero.
T2 stays "not met" in the record. The fix has not been scored on the test split; that needs a new pre-registered
run (an amendment), and I have not started one. Known remaining over-ask: "parso tak bharni hai" asks which date,
because "bharni hai" is not a future cue in the lexicon; it fails safe and is queued for lexicon review.


## R23. The fresh English check (A9, 2026-11-09)

150 random BFCL v4 live tasks in neither dev nor test (120 that should call a tool, 30 irrelevance), 3 models x 3
arms x 4 seeds at commit edce88f, run once under the pre-registered rules (PREREG A9). Nobody read the tasks before
the run. Mode minus `off`, pass^4 points, paired bootstrap 95% CI:

| arm | Qwen3.5-4B | Granite 4.0 micro | Ministral 3 3B | **pooled E1** |
|---|---|---|---|---|
| `annotate` | +0.0 [-2.7, +2.7] | -2.0 [-5.3, +0.7] | +0.7 [-1.3, +2.7] | **-0.4 [-2.2, +1.1]** |
| `both` | -2.0 [-4.7, +0.0] | -5.3 [-9.3, -1.3] | +0.7 [-1.3, +2.7] | **-2.2 [-4.2, -0.4]** |

**Verdicts.**
- **E1 for `annotate`: met.** The pooled lower bound is -2.2, above the -3 line. English text is not hurt by
  annotating. My A9 expectation of a lower bound near -4 to -6 was too pessimistic.
- **E1 for `both`: not met.** The pooled lower bound is -4.2, and the interval excludes 0: `both` costs about 2 points
  in English (Granite 5, Qwen 2, Ministral 0). The expectation that `both` would sit between -3 and 0 held.
- E3: wrong-value rates were flat in English (16.5 / 16.7 / 17.0% Qwen; Granite 16.3 / 17.3 / 16.0%; Ministral
  18.7 / 17.5 / 15.2%), and irrelevance behaviour is identical across arms (15.0, 34.2 and 5.8% wrong calls per model).

**Where the `both` cost comes from (post-hoc, no tasks read).** `both` flags 4.3 to 5.5% of English trials (`off`
0.7 to 1.0%). In the flagged trials the verify step saw an ambiguous time ("5 o'clock" with no AM/PM) or date
(12 to 16 per model), or repaired a time or date (7 to 16). A flag is an abstention, and the benchmark gives no
credit for asking. So most of the English cost is the guard doing what it is designed to do, on English turns where
no one needs it.

**What this means.** `annotate` is safe to leave on for mixed traffic. `verify` should apply to Hindi/Hinglish
turns, not English ones. A language gate is the obvious fix; it is not built, and testing it needs a new fresh
sample because this one is now spent. Until then the honest line is: annotate costs nothing detectable in English,
and `both` costs about 2 points there in return for fewer wrong values on Hinglish.


## R24. Simulated-ASR stress test of the verifier (dev, CPU only, 2026-11-12)

**What it is.** `scripts/asr_stress.py` takes the dev value-heavy Hinglish tasks that have a checkable value field
(21 of 23), corrupts each turn the way ASR output tends to be (spelling noise, dropped words, fillers and repeats,
merged words, numbers written as digits, and a combination), and asks the verifier's `check_argument` what it does
with the **correct** gold value, 40 random corruptions per task. This is **simulated** text, not recorded speech; it
says nothing about real ASR error distributions (that is v2) and uses dev tasks, so it is a failure-mode check, not a
benchmark.

**Outcomes per value field:** survives (agree) / kept (nothing in the turn supports or contradicts it; the gateway
keeps the value) / flagged (ambiguous; the gateway asks) / **corrupted** (the verifier would overwrite a correct value
at confidence >= 0.9).

**It found a bug first.** On *clean* text only 71% of correct values survived and 29% were "kept (unsupported)":
amounts without a currency word ("dedh hazaar", "299 ka recharge") gave the verifier nothing to compare, and a quantity
field described as "kg for solids, litre for liquids" forced the wrong unit. Both were fixed (PR 56; support only,
never a repair).

| corruption | survives before -> after | kept after | flagged after | corrupted (after) |
|---|---|---|---|---|
| clean (41 fields) | 71.4% -> **100.0%** | 0.0% | 0.0% | 0.0% |
| spelling noise | 56.8% -> 80.1% | 15.5% | 1.7% | 2.6% [1.2, 4.2] |
| dropped words | 59.3% -> 83.9% | 13.8% | 0.6% | 1.7% [0.4, 3.3] |
| fillers and repeats | 62.8% -> 89.2% | 7.5% | 1.4% | 2.0% [0.5, 3.8] |
| merged words | 59.8% -> 83.6% | 13.7% | 1.3% | 1.4% [0.1, 3.3] |
| numbers as digits (41 fields) | 69.0% -> 97.6% | 0.0% | 0.0% | 2.4% [0.0, 7.1] |
| combined | 45.8% -> 66.8% | 27.9% | 1.9% | 3.5% [1.4, 6.0] |

(1,640 field checks per random corruption; 95% CI over tasks.) The fix changes only the "kept" and "survives" columns;
the corrupted column is identical before and after. The fix was made looking at dev tasks, so its effect on held-out
data still needs a fresh run.

**Reading it.** Under every corruption the verifier overwrote a correct value 1 to 4% of the time and mostly fell back
to "no support" (7 to 28%) instead of guessing, which is the intended failure direction. Real ASR errors are
correlated (a misheard digit changes the value itself) and will be harder; a corrupted-value rate of a few percent
on simulated noise is a floor for the audio work, not a forecast. Unmarked amounts are never repaired, so a misheard
"paanch sau" read as 50000 by the model is caught only where a currency word or annotation supports the right value.

## R25. The language gate on fresh sample B, and a 9B model (A10/A11, 2026-11-12)

Run as one Kaggle job (T4, commit 57e14cc, model hashes match harness/models.yaml for the 3 pinned models; the 9B hash
is recorded only). Compare arms within this job only; the GPU differs from the local RTX 3050 used elsewhere. The job
predates the PR #56 verifier fix, so the fix is not measured here.

**A10, fresh English B (136 tasks, 4 seeds, pass^4).** `both` with the language gate minus `off`:

| model | both - off | wrong-value off / both |
|---|---|---|
| qwen3.5-4b | -0.7 [-2.2, +0.0] | 14.9% / 15.1% |
| granite-4.0-micro | -1.5 [-3.7, +0.0] | 17.3% / 18.8% |
| ministral-3-3b | -0.7 [-2.2, +0.0] | 12.9% / 13.6% |
| pooled | -1.0 [-2.2, +0.0] | |

**G1 met** (lower bound -2.2 vs the -3 limit). This was better than my ~60% expectation implied for the bound.
Compare A9, where ungated `both` was -2.2 [-4.2, -0.4] and not met. English still costs a little (point estimates are
all negative, granite's wrong-value rate rises 1.5 points), so the claim is "within the pre-set tolerance", not "free".

**G3, dev Hinglish retention (descriptive).** `both` minus `off` on value-heavy Hinglish (n=23): +56.5, +60.9, +56.5
(4B, granite, ministral), all lower bounds above +30. On BFCL Hinglish (n=57) the effect is about zero
(-1.8 to +3.5, CIs span 0), as before. The gate did not remove the gain where the gain exists.

**A11, 9B vs 4B (dev, descriptive).** Value-heavy Hinglish, `off` pass^4 26.1 (9B) vs 21.7 (4B); `off` wrong-value
59.8% vs 55.4%. With the guard: +60.9 [+39.1, +78.3] for 9B. Under the pre-written rule (within 10 points), **the
spoken-value gap is not a small-model artifact** on these tasks, and a 9B model does not come near the 10% bar. On all
126 dev tasks the 9B gain is +16.7 [+9.5, +24.6] vs +20.6 for the 4B. Caveats: one model family, dev tasks the
normalizer was developed against, 23 Hinglish value-heavy tasks; larger or hosted models are untested.
