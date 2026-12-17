# data/

Measured runs land here — **one directory per run** — once a result clears the gates in
[`../METHOD.md`](../METHOD.md) §4 (a blind rotating holdout, judged by the published panel with its known-answer
controls, unjudged units within 5 %, the exposure floors of §6). It is empty today **on purpose**: publishing an
unmeasured or unchecked figure would break the discipline the whole method exists to enforce (see the honesty gate
in [`../README.md`](../README.md)). No run was published here under versions 1.0 or 2.0 of the method.

## What a run directory will contain

```
data/<run-id>/
  draw.json            the published draw: seed, sampler version, repositories with the commit each was measured at,
                       recency strata, and every discard with its reason
  preregistration.md   what was fixed at cycle open (METHOD.md §4.1)
  lines.csv            every drawn repository once, with its lines at the measured commit and the counter used
  README.md            tool pins (versions + container digests) and default configs; the judges' model id and version;
                       the excerpt rule; consumption context
  <tool>/
    findings.jsonl     the tool's raw normalized findings (the OUTPUT — not the tool)
    population.csv     units per repository and dimension
    dimensions.csv     the dimension classification in force (scored / advisory) and any reclassification
    sample.csv         every sampled unit with its stratum and sampler hash
    panel/             the prompt, the rule definitions given, every excerpt as each judge saw it, every judge's raw
                       answer, which judges were counted, and the controls with their known answers
    verdicts.csv       one verdict per sampled unit (see ../tools/verdicts.schema.json)
    audit.csv          the random audit of panel verdicts, with the auditor's reasons
    cases.csv          every known-answer case: source, concept, mapped dimensions, found or missed, matching finding
    mapping.json       the tool's rule-to-concept mapping used for recall
```

Recompute any published figure from these files with [`../tools/noise_stats.py`](../tools/noise_stats.py),
or re-derive it the other two ways in [`../REPRODUCE.md`](../REPRODUCE.md).

## Status

_No measured run is published yet._ CCA's first result publishes here when a blind rotating-holdout run has been
judged and audited under the method. Until then the method, the panel prompt, and the tooling above are the claim;
the target is set in `../METHOD.md` §11.
