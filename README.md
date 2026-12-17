# cca-benchmark

The public **method, evidence, and tooling** behind CCA's claims about its own false alarms and recall — so a
stranger with no access to us can check the numbers. "Ask the other tools for theirs."

CCA, the Canine Code Analyzer by [Canine Development](https://canine.dev), runs a scheduled codebase survey and produces one
reproducible 0–100 Code Assurance Index with a ranked "what to fix next". This repository is where we publish
**how we measure how often CCA says something untrue, and how much of what is there it finds**, the **data** a
published result rests on, and the **open scripts** to recompute it. If CCA states a figure, everything you would
need to audit it lives here.

## What we publish, and what we do not

Two figures, both properties of the detector rather than of the code it reads:

- **False alarms per 1,000 lines** of code scanned: how often a finding's claim is untrue at the code it cites, or
  is about code that is not the product's (vendored, generated, a fixture).
- **Recall**: of the cases where the right answer is known, how many CCA finds.

Both per language and per dimension, for scored and advisory dimensions apart, never merged.

We **do not** publish a noise **percentage** (false findings as a share of all findings). A share depends on the
code as much as on the detector: on code with no real problems every finding is noise; on code with thousands, one
false finding is a rounding error. It also rises when a team fixes true findings early and the false ones stay. And
the cheapest way to lower it is to report less. [`METHOD.md`](METHOD.md) §2.3 gives the reasoning in full.

## This is not CAI, on purpose

Two different things, kept at arm's length in two repositories:

- **[CAI](https://github.com/code-assurance-initiative/CodeAssuranceIndex)** ([codeassuranceindex.info](https://codeassuranceindex.info)) — the open **standard**:
  how *any* Code Assurance Index score is made and verified. Vendor-neutral by design; anyone can implement it.
- **This repo (`cca-benchmark`)** — **one product's self-measurement**: how often *CCA* is wrong and how much it
  misses, measured against a published protocol. This is CCA's evidence, not the standard.

Folding a vendor's self-measurement into the neutral standard would quietly make "open standard" mean "CCA's
home turf". So they stay separate. The *score's* reproducibility is a CAI matter; the *false-alarm and recall
measurement* is here.

## What's here

| | |
|---|---|
| [`METHOD.md`](METHOD.md) | The frozen measurement protocol — what a false alarm is, the two figures, the rotating holdout, the judging panel and its controls, the statistics, the exposure floors. |
| [`judge/false-alarm-panel-prompt.md`](judge/false-alarm-panel-prompt.md) | The exact prompt each panel judge is given, and how five judges' answers become one verdict, so the judging is reproducible. |
| [`tools/noise_stats.py`](tools/noise_stats.py) | Open, dependency-light: recompute false alarms per KLoC with its cluster bootstrap interval, recall as k of n, the exposure checks and the concentration analysis **from a run's published files** — ours or your own. |
| [`REPRODUCE.md`](REPRODUCE.md) | How to re-derive a published figure three independent ways. |
| [`data/`](data/) | Where the published draws, raw findings, every verdict and the recall cases land — **with the first measured result** (see below). |

## What's deliberately **not** here

- **The engine / analyzer / scanner.** That is the product, and it stays private. You don't need it: we publish the
  engine's *findings* as data, and you check the figures against those.
- Any customer or private code.
- **Any unmeasured or internal number.** See the honesty gate.

## The honesty gate (why `data/` is empty today)

A figure is only worth publishing if it was **measured on a blind holdout, judged by the published panel with its
controls, and checked by the published audit**. Until a result clears that bar we publish the **method**, never an
achieved figure:

- **Target:** fewer than 0.1 false alarms per 1,000 lines (one in 10,000 lines) over scored dimensions, in every
  published language, on the upper bound of the interval; goal fewer than one in 100,000 ([`METHOD.md`](METHOD.md) §11). The
  earlier target, an audited noise share below 5 %, is withdrawn with the percentage it was stated in.
- **No achieved CCA figure** appears anywhere here (or in our marketing) until a fresh-holdout run has been judged
  and audited under this method. When it is, the full run — the published draw, raw findings, every judge's answer,
  the controls, the audit and the recall cases — publishes into `data/`, and you can re-run the arithmetic yourself
  with `tools/noise_stats.py`.

No result was ever published under versions 1.0 or 2.0 of the method.

The published literature we measure *against* (independent measurements of mainstream tools) is summarised in
`METHOD.md`; the verbatim-quote evidence archive for those third-party figures is added after a citation/legal pass.

## License

[Apache-2.0](LICENSE). (Data files added later may additionally carry a data license; noted per directory.)
