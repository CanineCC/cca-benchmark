# Reproduce a published figure

When a measured result is published into [`data/`](data/), you can check it **three independent ways** — none of
which needs CCA's engine. (The engine is private; we publish its *findings* as data, and you audit those.)

Each published run is a directory `data/<run-id>/` holding the published `draw.json` (seed, sampler version, the
drawn repositories with the commit each was measured at, recency strata, and every discard with its reason), the
pre-registration as published at cycle open, `lines.csv` (every drawn repository's lines at its measured commit),
and per tool: the raw normalized `findings.jsonl`, `population.csv`, `verdicts.csv` with every judge's raw answer
beside it, the controls with their known answers, `audit.csv`, `cases.csv`, the rule-to-concept mapping, the
dimension classification in force (which dimensions were scored and which advisory), and the run's `README.md`
(tool pins, the judges' model id and version, the excerpt rule, consumption context).

**Re-run the draw yourself.** The repository sampler is `SHA-256(seed ␟ language ␟ samplerVersion ␟ repoId)`
ascending, keeping the first `max(reserveFloor, ⌈reserveFraction × eligible⌉)`. The finding sample is, per
(language, dimension), `SHA-256(seed ␟ language ␟ dimension ␟ samplerVersion ␟ repoId ␟ fingerprint ␟ site)`
ascending, keeping the first `samplePerDimension`. Same seed and same inputs must give the identical sets — that
check is the point of publishing the seed.

## 1. Recompute the arithmetic (seconds)

Trust nothing about our reported figures — recompute them from the published files:

```bash
python3 tools/noise_stats.py \
  --verdicts   data/<run-id>/<tool>/verdicts.csv \
  --population data/<run-id>/<tool>/population.csv \
  --lines      data/<run-id>/lines.csv \
  --cases      data/<run-id>/<tool>/cases.csv \
  --audit      data/<run-id>/<tool>/audit.csv \
  --by-dimension
```

This re-derives false alarms per KLoC per language and scope, per dimension and pooled, with the cluster bootstrap
interval (the primary interval), the repository-weighted average and leave-one-out range, the exposure and void
checks, the concentration analysis, recall as k of n per arm, language, scope and dimension, and the audit's two
disagreement counts. It should match the published figures to the last digit. Add `--bar X` to test a claim of
"fewer than X false alarms per KLoC". Try it now on the synthetic sample (clearly fake data, for exercising the
script only):

```bash
cd tools
python3 noise_stats.py --verdicts example-verdicts.synthetic.csv --population example-population.synthetic.csv \
  --lines example-lines.synthetic.csv --cases example-cases.synthetic.csv --audit example-audit.synthetic.csv
```

## 2. Re-run the panel on our findings

Take our published sample, hand each batch to the [published panel prompt](judge/false-alarm-panel-prompt.md)
with any capable model (the run names the model we used), with the code read at the manifest's pinned commit and the
published controls mixed in, five judges each in its own session and order. Apply the published rule for turning
their answers into verdicts, write your own `verdicts.csv`, and run `noise_stats.py` on it with our population and
lines. Disagreement is the interesting part: every judge's raw answer is published, so you can see where a panel
split and why.

## 3. Audit our verdicts by hand

Pick any sampled unit, check the repository out at the pinned commit, read the claim and the code, and decide one
thing: **is the claim true here?** A false needs a concrete disproof; uncertain is true. This is the audit G2
publishes, done in the open. If you find a unit the panel called true that you can disprove, that is a false alarm
our figure did not count — tell us, with the disproof.

## …and the full end-to-end

To go all the way — clone the drawn repositories at the commits they were measured at, run **your own** scanner over
them, sample its findings with the same seeded rule, judge them with the same prompt and controls, count the lines the
same way, and compute its false alarms per KLoC; score it on the same known-answer cases for recall. That is the
head-to-head the method is built for. We publish *our* findings, not our engine, so you can't re-run CCA itself —
but you can hold any tool, including ours, to the identical, published standard. Ask the other tools for theirs.
