# The CCA noise-measurement protocol

**Version 3.0.1, adopted 17 December 2026.** This is the frozen method by which CCA measures its own — or
any tool's — false alarms and recall. It is fixed *before* any measured run, so no methodological choice can be made
after seeing a number we like.

Read this with [`REPRODUCE.md`](REPRODUCE.md) (how to check a result) and
[`judge/false-alarm-panel-prompt.md`](judge/false-alarm-panel-prompt.md) (the exact judging instruction).

> **What changed in 3.0, and what did not.** No noise **percentage** is published any more. A share of findings
> depends on the code as much as on the detector, so it cannot describe the detector (§2.3). Two figures that
> belong to the detector are published instead, the two that screening tests and medical imaging report:
> **recall** on cases with a known answer, and **false alarms per 1,000 lines of code scanned** (per KLoC). A false
> alarm is a finding whose claim is **untrue** at the cited code, or that is about code that is not the product's;
> the classes that asked whether a maintainer *would act* on a true finding leave the published figure (§1.1).
> Judging moves from one machine judge anchored by human raters to a **panel of five judges with planted
> known-answer controls**, checked by a published random audit (§4 G2). The holdout, the sampler, pre-registration,
> the frozen engine and the scored/advisory split are unchanged. §12 records this in full.

---

## 1. What is counted — the false alarm

A false-alarm figure is meaningless without a stated definition of the event being counted. Every judged finding
receives exactly one of two verdicts:

| Verdict | Rule |
|---|---|
| **false** | The finding's claim is **untrue at the cited code**: the code is not what the claim says, the mechanism the claim names is not there, a mitigation the claim ignores is present at the site, or the claim names the wrong thing (package, version, symbol). **Or** the finding is about code that is **not the product's** — vendored third-party source, generated or minified output, a test fixture or sample input — presented as the product's own code. The judge must be able to **state the concrete disproof** — file, line, mechanism — not merely disagree. |
| **true** | Everything else, **including everything uncertain.** The judge never manufactures a false alarm; ambiguity is resolved in the tool's favour. A "false" without a stated disproof counts as **true**. |

**"Not the product's code" yields to the rule's own definition.** A rule whose claim is *about* test code, or whose
published definition includes a kind of file (for example, a secrets rule defined to cover credentials in a local
development configuration), is not false for firing there. Where a rule's definition settles what counts, that
definition is given to every judge, word for word, and published with the run (§10). A judge never applies its own
view of what the rule ought to cover.

**Tool-level summary claims** (e.g. "0 vulnerable dependencies" asserted as a score) are judged under the same rule
but recorded separately, never mixed into the false-alarm figure: a count over a mixed population is ill-defined.

**Two flags travel beside the verdict and are published separately, never folded into the figure:**

- *evidence-defect* — the finding is right in substance but wrong in coordinates (line, range, magnitude). If a
  developer can still locate and verify it, the verdict stays **true** and the flag increments a published
  evidence-defect count; if the corrupted evidence defeats verification, the verdict is **false**.
- *did-not-clear* — a sampled finding was fixed, the code rescanned, and the finding failed to clear (a
  fingerprint or detection defect). Published where it was measured, kept out of the figure: it measures the
  fix-verification loop, not whether a claim was true.

### 1.1 What left the published figure, and why

Versions 1.0 and 2.0 counted four kinds of noise. Only the first, **false-positive**, survives, as the false alarm
above. The other three asked a different question:

- **opinion-not-fact** — the measurement is accurate, but its framing goes beyond what it supports;
- **redundant** — true, but adds nothing a reader could act on separately;
- **shape-irrelevant** — true, but applies an expectation foreign to the kind of software scanned.

All three ask **"would an informed maintainer act on this?"**, not **"is this claim true?"** The second question
has an answer in the code, and anyone with the code can check it. The first is a question of taste. Two careful
reviewers can disagree on it with no fact that settles them, so a figure built on it cannot be replayed by a third
party, which is the whole point of this repository. We measured how well it can be judged. In September 2026 a
careful finding-by-finding review by a large AI model, reading the code, and the smaller machine judges agreed on the
old question at Cohen's κ **0.12 – 0.16**. In December 2026, 150 verdicts of the machine judge then in use were
re-judged by four models against a blind reference review, again by a large AI model reading the code; κ ran from
**−0.12 to +0.31**. Neither reference was a person; both show that careful readers and judges do not agree on this
question, and a question they cannot agree on does not produce a measurement.

Leaving the taste classes out makes the figure **narrower, not softer**: a finding that is true but not worth
acting on is a real cost to a reader, and this figure does not count it. That is stated wherever the figure is
published. Whether a true finding is worth acting on is a separate question, and this protocol does not define a
published figure for it.

### 1.2 The unit: one claim at one site

The counting unit is **one claim at one site**. A finding that names one site is one unit. A finding that names
several sites of one repeated pattern (the engine publishes such a pattern as one finding naming every site, §4.2)
is **one unit per named site**: each site is a separate place the reader must check, and a separate place the claim
can be untrue.

**The cross-lens collapse of 2.0 is no longer a counting step.** In 2.0, detections of the same issue at the same
site by several lenses (dimensions) were collapsed into one logical finding before classifying. That rule existed so
that a true issue seen by two lenses was not scored as one valid finding plus one *redundant* one. With the
redundant class gone, that cannot happen: a true finding is never counted, however many lenses report it. For an
untrue claim, each lens that makes it shows the reader a separate untrue finding, so each counts once in its own
dimension. Collapsing them would lower the figure, the direction a self-measurement must not lean, and it needed a
judgement of "same issue" before sampling that cannot be made mechanically and replayed. A unit is identified by
repository, finding fingerprint and site, all of which the run publishes.

## 2. The two published figures

★ **Both figures are defined over a stated dimension scope, and the scope is part of the figure** (§3). A figure
quoted without one averages two different questions.

### 2.1 False alarms per 1,000 lines (FA/KLoC)

For a tool *t* on the drawn holdout *H* of a language *L*, over a dimension set *S*:

```
                     Σ  over dimensions d in S:   N_d × f_d / n_d
FA/KLoC(t, H, L, S) = ──────────────────────────────────────────────
                     Σ  over repositories r in H:  lines_r / 1000
```

- **N_d** — the units (§1.2) dimension *d* published on the language's drawn repositories, each repository scanned
  once, at the commit the cycle measured (G1). Every unit counts, not only those of repositories with many.
- **n_d, f_d** — of the units of *d* drawn into the sample (§4 G2), how many the panel decided, and how many it
  decided **false**. f_d / n_d is the **judged-false share** of the stratum. It is an intermediate quantity: it is
  published in the run's data so the arithmetic can be replayed, and **never as a headline**.
- **lines_r** — the lines of the product's own code in repository *r* at the measured commit: non-blank,
  non-comment lines of the source files the scan analysed, excluding test code and files the scan classified as
  vendored or generated. A comment line is one that holds only comment (line, block, nested and documentation
  comments); text inside a string or other literal is code, whatever it looks like. The counter is `code-lines/1`;
  the counter and its version are pre-registered (§4.1) and every repository's count is published.
  **Each repository counts once**, whichever language or dimension is being reported, and a repository with no
  finding at all still counts in the denominator.

The estimate is **stratified by dimension**: each dimension's judged share is applied to that dimension's own
population. A dimension that publishes many findings and is judged at the same sample size as a quiet one is
neither over- nor under-weighted.

Published per language and scope, per dimension, and pooled across languages per scope (the sum of every language's
estimated false alarms over the sum of every language's lines). Each carries its interval (§5).

### 2.2 Recall

```
recall(t, K, S) = known cases in K, in scope S, that t found
                  ───────────────────────────────────────────
                        known cases in K, in scope S
```

*K* is a set of **cases with a known answer**: code where a defect of a named concept is known to sit at a named
site, because it was planted, or because the code's own documentation lists it. A case is **found** when the tool
reports, at the keyed site, a finding of a rule the tool maps to the case's concept. The sources of cases, the
matching rule and what publishes are in §4 G3b. Recall is always published as **k of n** with its interval, never as
a bare percentage, and per language and dimension where the cases allow.

### 2.3 Why these two, and not a share

Versions 1.0 and 2.0 committed to a noise **percentage**: noise findings over judged findings. It is withdrawn,
because a share of findings answers "a percentage of what?" with *the code*, not the detector:

- **A codebase with no real problems makes every finding noise.** An engine that raises one false alarm there shows
  100 %. The same engine on code with 10,000 real problems and the same one false alarm shows 0.01 %. Nothing about
  the detector differs between the two.
- **It moves when the code's owners fix true findings earlier.** A team that clears true findings before the scan —
  for instance with a linter on changed files — leaves the scan fewer true findings and the same false ones. CCA
  honours no suppression of any kind, so the false ones stay, and the share rises with no change in any detector.
- **The cheapest way to improve a share is to report less.** Every real issue a tool misses is a true finding absent
  from the denominator, so a tool that misses more looks cleaner. A programme that optimises a share is being paid to
  suppress detection, and will be — not through bad faith but because that is what the number rewards. Closing a
  false negative can make a share worse, since newly detected findings carry their own error rate. (2.0 already said
  this, in G3b, and published valid and noise findings per 100k lines beside the share for that reason. 3.0 draws
  the conclusion: the share is not published at all.)

**False alarms per KLoC** belongs to the detector: how often it says something untrue, per amount of code it reads.
It does not move when the code has more or fewer real problems, or when the owners fix true findings earlier. It is
the figure medical imaging publishes as false positives per image beside sensitivity (FROC analysis).

It is **not** independent of the code in every respect, and we say so: code dense in look-alikes of a defect raises
false alarms on any detector. That is why it is published per language and per dimension, on a holdout drawn by a
published sampler (G1), and why two cycles are compared only with that caveat stated.

**Neither figure is published without the other.** False alarms per KLoC alone rewards silence exactly as a share
did: a tool that reports nothing has none. Recall is what makes silence visible. Two tools, one reporting 42 true and
8 false findings per 100k lines, the other 12 true and 2 false: the second raises fewer false alarms per KLoC, and
recall shows the first finds more than three times as much of what is there. A reader needs both, and gets both.

**Not published:** the judged-false share as a headline (it is a share, with every defect above); a merged figure
over scored and advisory (§3); any signal-to-noise ratio (its "signal" is the code's quality, not the detector's).
A share measured on a corpus held fixed can serve inside an engineering team to compare two versions of one rule; it
is not a property of the detector, and this protocol does not publish it.

## 3. What the published figures cover — scored and advisory dimensions

A tool's dimensions divide into two kinds, and the distinction is a **product** decision that predates any
measurement:

- **Scored dimensions** contribute to the score a user is given. They price something.
- **Advisory dimensions** do not, and cannot. They are surfaced to the user and explicitly cannot move the score,
  because the detector is not trusted enough to price with.

Both figures of §2 are published for two scopes, always together, and neither alone:

| | scope | what it answers |
|---|---|---|
| **scored** — *the committed figures* | dimensions that can move a user's score | the false alarms in, and the recall of, what a user is actually scored on |
| **advisory** | dimensions that cannot | how much we should trust the detectors we already declined to price with |

**Every published headline, claim and target in this protocol refers to the scored scope** unless it says
otherwise. There is no third, merged figure, because:

1. **A merged figure describes something no user is scored on.** Mixing a measurement of the product with a
   measurement of detectors we have already declared untrusted answers no question anyone asked.
2. **★ A merged figure is not comparable across languages.** Advisory coverage is uneven: a dimension family that
   only analyses one language contributes advisory findings for that language and none for the others. A merged
   cross-language table can therefore rank languages in the **wrong order** — not merely imprecisely — because one
   language carries a whole category the other does not. Publishing merged numbers side by side is a
   comparability defect, not a rounding one.
3. **The advisory figure is what justifies the category.** Advisory exists *because* those detectors are not
   trusted. Showing that they are also the ones raising more false alarms is the distinction doing its job.

A unit whose dimension is scored is in the scored scope; the scope is a property of the dimension and is fixed for
the run (§10 item 6). A recall case counts in a scope when the tool maps a rule of a dimension in that scope to the
case's concept, and is found in that scope when such a rule found it. A case the tool maps no rule to is **missed in
both scopes**: a mapping can never take a case out of a denominator.

### 3.1 ★ Reclassification must be published — the rule that keeps this honest

If the commitment covers only scored dimensions, then "advisory" becomes a place to put a noisy detector and keep
the headline down. That is the same defect as choosing a holdout by the outcome it produces, and this protocol
exists to make such choices impossible or visible.

Therefore:

- **A dimension is advisory because of what it is permitted to do — price, or not price — never because of how it
  measured.** Classification is a product decision, taken and recorded before a measurement.
- **A dimension moved into or out of the advisory set after it has been measured is named in the next
  publication, with both figures of both scopes before and after the move.** A reclassification that silently
  changes a published number is indistinguishable from tuning the number.

Without the second rule the commitment validates itself: we would be promising to publish the false alarms in
whatever we chose to count.

## 4. The publication gates

A number is publishable only when its gates are green. Publication is mechanical, not editorial.

- **G1 — Blind, rotating holdout.** No published measurement is taken on repositories chosen after their results
  were known. Each **cycle** draws a fresh reserve per language, **before** any of that cycle's outcomes exist,
  by a **published seeded sampler**: repositories are ranked by `SHA-256(seed ␟ language ␟ samplerVersion ␟
  repoId)` ascending and the reserve is the first N eligible, where `N = max(reserveFloor, ⌈reserveFraction ×
  eligible⌉)`. **The seed is generated, not chosen**, and published at cycle open with the sampler version, the
  full drawn set (owner / name / commit measured) and every discard with its reason. A third party re-runs the
  ranking and confirms we did not pick our repositories.
  - **Nothing is permanently consumed.** Closing a cycle releases the reserve back to the pool; the next cycle
    draws again from a new seed. This is what makes the holdout *rotating* rather than sealed, and it is why a
    repository's measurement is anchored to the commit that cycle measured it at rather than pinned for ever.
  - **Eligibility is a boolean, and health only.** A repository is eligible when it clones, builds and completes
    a scan non-degraded. No score, verdict, finding count or false-alarm figure of any kind is reachable by the
    sampler.
  - **Recency strata** are recorded per drawn repository and published with the draw, so a reader can see how
    much of the reserve had been seen before.
  - **A language that cannot assemble a clean reserve is published as not validated for that cycle, with its
    reason and counts** — it is never silently omitted, and it never blocks the other languages.

- **G2 — Judged by a panel with known-answer controls.**

  **The sample.** The frozen engine (§4.1) scans every drawn repository once. Its units (§1.2) are grouped into
  strata, one per (language, dimension). Within each stratum the units are ranked by `SHA-256(seed ␟ language ␟
  dimension ␟ samplerVersion ␟ repoId ␟ fingerprint ␟ site)` ascending — the cycle's published seed, so the sample
  is fixed by the draw and the scan, and nobody chooses it — and the first `samplePerDimension` are judged; a
  stratum with fewer units is judged whole. `samplePerDimension` is pre-registered (§4.1). The sample is not
  capped per repository: within a stratum every unit has the same chance, which is what makes the stratified
  estimate of §2.1 unbiased; how much one repository carries is shown instead (G3d).

  **The panel.** Each sampled unit is judged by **five independent judges**. A judge sees the **claim** as the
  tool stated it and the **code at the cited site at the measured commit** (the marked lines with the surrounding
  context the published excerpt rule gives; for a claim about the repository rather than a line, such as its
  history, the evidence the claim rests on, read at that commit), plus the rule's definition where one is
  published (§1). It never sees the tool's name, another judge's answer, or any earlier verdict. Each judge
  answers **true** or **false** per unit, with the concrete disproof for every **false** (§1). Units are judged in
  batches of one stratum; each judge sees its batch in its own seeded order, in its own session.

  **Controls.** Every batch carries **planted known-answer controls** — at least one whose claim is known true and
  one whose claim is known false — in the same form as the sampled units, so a judge cannot tell them apart. The
  control set is fixed and published before the cycle opens. **A judge that gets any control in a batch wrong is
  not counted for that batch.**

  **The verdict.** A unit is **false** when at least **four** counted judges say false with a stated disproof,
  **true** when at least four say true, and otherwise **uncertain**, which **counts as true** (§1). A batch with
  fewer than four counted judges decides nothing: its units are **unjudged**, and the batch is judged again by a
  fresh panel. Units still unjudged are published as such, by stratum, and leave n_d (§2.1). **Unjudged units
  above 5 % of the sample VOID the run** — it does not pass with a caveat; it means the instrument was unfit to
  run, and it is fixed and run again — because unjudged units concentrate where the evidence is thinnest, and
  dropping many of them would move the figure for reasons unrelated to the tool.

  **The model.** The judges' model is named, with its exact version, in the published run, together with the
  prompt ([`judge/false-alarm-panel-prompt.md`](judge/false-alarm-panel-prompt.md)), the excerpt rule, the panel
  size and the quorum. Five judges of one model share that model's blind spots: **agreement measures consistency,
  not correctness.** The controls catch a judge that does not read; the audit below catches a panel that is
  consistently wrong.

  **The audit.** After the panel has decided, a random sample of `auditSize` decided units (pre-registered, §4.1;
  drawn by the same seeded hash over the run's decided units, false and true alike) is reviewed by a person, blind
  to the panel's verdict, under the same rule of §1, with the whole repository at the measured commit available.
  The run publishes every audit verdict with its reason, who audited by role and whether they built the engine, and
  the result as two counts with their intervals: panel **false** that the auditor found true, and panel **true**
  that the auditor found false. The audit changes no verdict and no figure; it is published beside the figure, in
  the same row, so a reader sees how far the panel can be trusted. At a small `auditSize` it is a tripwire for a
  gross failure, not a measurement of the panel's error rate, and the run says so.

  **What this replaces.** 2.0 used one machine judge anchored to two human raters (κ ≥ 0.8, the three rungs), then
  a four-model cascade with human adjudication of splits. Both judged the five-class question, which §1.1
  withdraws. A person now checks the panel by a published audit rather than serving as a second measuring
  instrument, which cycle 1 showed does not hold: its 500-item human audit was answered at a **median of nine seconds
  per item**, a screening pass rather than review. That is a measurement of the instrument, taken from timestamps,
  and every figure derived from that audit's verdicts stays withdrawn and uncited. Cycle 1 published nothing.

- **★★ G3b — RECALL: where the known answers come from, and what publishes.**

  A false-alarm figure reports what a tool said that was untrue, and nothing whatever about what it failed to say.
  Recall is its pair (§2.3). It can be measured only where the answer is known, so the sources matter:

  1. **Planted cases.** Small repositories written with defects planted at known sites (**must-fire**) and
     look-alikes that are not defects (**must-not-fire**, "traps"), each with an answer key — for example the
     public training set of the Code Assurance Initiative, scored by its public harness. A must-fire is found when
     the tool reports a finding of a rule mapped to the case's concept at the keyed file and lines, as the harness
     defines the match.
  2. **Known-defect applications.** Public applications written to be vulnerable, whose **own documentation** lists
     their defects (a planted-bug list, the official solution or challenge guide). Keys come from that
     documentation only, never from a scanner. **Recall only**: code written to be wrong cannot calibrate false
     alarms.
  3. **Mutants.** A real public repository with a planted-defect patch applied, so a known answer sits in a real
     code shape. Each mutant is measured against its own plants only, on recall only.
  4. **Blind holdouts of known-answer cases** that the engine's development never sees, such as the CAI's
     quarterly holdouts, scored by their coordinator.

  **Two arms, always published together.** Sources 1–3 are used in developing the engine; recall measured on them
  is a regression floor and tends high. Source 4 is blind. Both publish, with the gap between them (§4.1), and a
  recall figure always names its arm. A (language, dimension) with no known-answer case publishes **"recall not
  established"**, never a blank and never an assumed value.

  **The mapping is the tool's own.** Cases are keyed by concept; which of a tool's rules answer which concept is
  the tool's statement, published with the run. A rule that would have matched a case had the mapping included it
  does not count as found, and a case whose concept no rule is mapped to counts as missed (§3).

  **What a run publishes per case:** its id, source and pinned version, language, concept, the dimensions the
  mapping assigns, found or missed, and the finding that matched. **Traps fired** on planted cases are published
  beside recall as their own count; they are not added to false alarms per KLoC, because code written to contain
  look-alikes is not a sample of code anyone ships. Where a source's keys are not public at the time of the run,
  the run names the source and publishes the per-case results, and the recall figure is marked as resting on
  cases a reader cannot yet inspect.

  **Other recall evidence**, published where it exists but never as the recall figure: the **gap ledger** (every
  issue later discovered to have been missed, recorded against the dimension that missed it, published as a
  standing count: the one recall signal that cannot be flattered); the **multi-vendor union** (with several tools
  measured on one holdout, the union of their findings judged true approximates what is there, and no single
  vendor can compute it alone); **longitudinal** evidence (a change in a public repository that fixes something
  never flagged is a miss, established without judgement); and **blind review by practitioners** who find issues
  without seeing any tool's output.

  **★ Training discipline, which is where the damage would actually be done:**

  - **A change that suppresses detection must measure its recall cost before it lands**, on cases with known
    answers. "It reduced false alarms" is not a result; it is half of one.
  - **Every closed gap becomes a permanent regression case.** Recall regresses silently otherwise — there is no
    complaint from a finding that was not made.
  - **Gap-closing and false-alarm reduction carry separate budgets**, so the measured one cannot starve the
    unmeasured one.

- **★ G3c — COMPARABILITY: a false-alarm figure compares only tools making comparably falsifiable claims.**

  *"Line 42 dereferences a value that may be null"* is checkable — someone opens the file and it is true or it is
  not. *"This file is a hotspot with declining health"* is statistical and about where to spend attention: a
  reader may disagree, but cannot falsify it, and it has no clean false state.

  **A tool making the first kind of claim can be scored for false alarms; a tool making the second largely
  cannot.** So a naively published figure **penalises specificity** — the more checkable a tool's output, the more
  of it can be shown untrue. Comparing a pooled figure across tools with different claim mixtures is a category
  error, and this specification refuses to make it.

  Therefore, required of every published result:

  1. **A claim-specificity declaration** per dimension or rule family — *pointwise* (a specific location),
     *structural* (a named artefact's shape), *statistical* (attention or risk), or *advisory* (a recommendation
     resting on any of those).
  2. **The figure publishes per class, never only pooled.**
  3. **A recommendation is judged apart from the finding it rests on.** A detection can be true while its
     recommendation is wrong; the false-alarm verdict is about the claim (§1).
  4. **A tool with no falsifiable output receives no false-alarm figure**, and the table says *not measurable
     under this method* rather than leaving a blank that reads as clean.

  **★ Measurement-environment integrity is a pre-publication gate, not a caveat.** A finding class that depends on
  repository history cannot be measured in an environment where that history is unreadable — a contained scan
  without a readable `.git` will emit false "dormant" and false "unowned" verdicts. A result produced that way
  reports a harness defect as a product weakness. The environment is verified **before** the number publishes,
  never explained afterwards.

- **★ G3d — ONE REPOSITORY MUST NOT BE ABLE TO CARRY A LANGUAGE'S FIGURE.**

  A pooled figure lets a single large or unusual repository dominate its whole language: one repository with many
  false alarms and few lines can carry the language's numerator, and one very large repository can carry its
  denominator. CCA has observed the first directly.

  **The answer is not to exclude it.** Dropping a repository because its figure is high or low is selecting on the
  outcome — the defect this method exists to prevent, and one with a measured cost (a 50–250 finding cap moved
  csharp −15.5 points and java +9.3 on cycle 1). An outlier removed for being an outlier takes
  its information with it and leaves no trace that it was there.

  **Instead, report so domination cannot hide:**

  1. **Both averages.** Pooled (total estimated false alarms over total lines) *and* repository-weighted (each
     repository's own false alarms per KLoC, averaged with every repository equal). A large divergence between them
     IS the finding that one repository is carrying the figure.
  2. **The leave-one-out range.** The figure recomputed with each repository dropped in turn, published as a span:
     *"X per KLoC, or Y–Z depending which single repository is excluded."* This discards nothing, needs no
     judgement call, and tells a reader exactly what they need to know.
  3. **The per-repository distribution**, with each repository's lines and estimated false alarms, so the shape
     is visible rather than summarised.

  A figure whose leave-one-out range is wide is not wrong — it is a figure about a small number of repositories,
  and it must say so.

- **G4 — Claims against a bar.** A published figure publishes wherever it lands (§4.1). A claim that a figure is
  **below** a bar — "fewer than X false alarms per KLoC" — requires the **upper** bound of its cluster-bootstrap
  interval (§5) below X, over the scored scope, and is made per language; a pooled claim additionally requires
  that no single language's point estimate is at or above twice the bar. A claim that recall is **at least** a
  value requires the interval's **lower** bound at or above it. The bar CCA commits to is §11.
- **G3 / G5 — comparators and separation** (for head-to-head claims) raise the bar further and are not required for
  an absolute claim about one tool. (2.0's G6, a sub-1 % add-on, is withdrawn with the percentage it qualified.)

### 4.1 Pre-registration and the frozen engine

- **Pre-registration precedes the numbers.** Before a cycle's measurement begins we record, publicly, the
  commitment to publish the result in whichever direction it lands. A run whose result is published only if
  favourable is not a measurement.
- **What is pre-registered**, published at cycle open with the seed: the sampler version, `samplePerDimension`,
  `auditSize`, the panel size and quorum, the batch size, the control set, the judge prompt and excerpt rule, the
  rule definitions given to judges, the line counter and its version, the dimension classification (§3), the
  known-answer sources and their pinned versions for recall, and any cap on findings (§9). A choice not recorded
  here before the cycle opens cannot be made after.
- **The engine is frozen for the measurement.** A cycle names the exact build every pass must measure at, and no
  measurement of that cycle may ship engine code. A pass reporting a different build is refused, by name, rather
  than folded in — otherwise a published figure describes no particular version of the tool.
- **Two arms and the overfitting gap.** Where a cycle measures both a trained-on corpus and the blind reserve,
  both are published, and so is the gap between them. The gap is the quantity that says how much of an
  improvement was learning rather than fitting. For recall the arms are those of G3b.

### 4.2 The register of engine changes recorded before a cycle opens

§4.1 freezes the engine *for* a measurement. This is the other half of that rule: a change to **which rows the
engine publishes** moves the population a figure is taken over, so it is recorded here, dated, **before any pass of
the affected round is started** — never after a number is seen.

Each entry states what moved, what did not, and — where the available corpus cannot measure it — says so plainly
rather than presenting a silent corpus as a clean result. Per-change evidence lives in the engine repository at
`engine/docs/rulesets/PREREGISTER-RECHECK-FAILURE-DIRECTION.md`.

> **The entries below were recorded under version 2.0 and are kept as recorded.** Their reasoning uses 2.0's terms
> (the five-class taxonomy, ABN, pooled noise percentages), which 3.0 withdraws; a record is not rewritten after
> the fact. Under 3.0 the sites folded into one repeated-pattern row (the first row of the 2026-09-26 entry) are
> counted as one unit each (§1.2), and no figure stated in them is a 3.0 figure.

**2026-09-26 — six changes to the SAST (D29) and IaC (D31) published populations.** Recorded while all seventeen
languages stood at `g2_await` with **zero passes of the 2026-08-01 round begun**, so no published result spans any
of them.

| Changed | Not changed |
|---|---|
| A **repeated pattern is ONE finding that names every site.** Two collapses previously published one row naming a count and AT MOST FOUR files with no line numbers; the one published row now names **every site at `file:line`** with no elision, and the rows it stands for are disclosed as `repeated_pattern_sites_folded`. Measured over the 334-repository screen corpus: **1,906 published rows, ZERO rules moved**, with all 166 folded sites named on the surviving rows across 49 repositories. | **The published row count and the charge, both 1,906 and both unchanged.** Nothing enters or leaves the measured population; what changes is that the folded sites are now findable and counted. |
| **One vendoring vocabulary** replaces two that disagreed by fourteen directory names in both directions, so the same tree could be a third party's source for one lens and the product for another in one repository. Both lenses now exclude the union. | The definition of "vendored". Every added name is a tree the engine's own recorded evidence already called somebody else's source; nothing was newly declared vendored on judgement. |
| Two **fail-toward-deletion defaults became fail-toward-keeping**, both where the guard had established nothing: an unreadable documentation corpus no longer proves a tooling script unpublished, and the PowerShell fetch-exec comment gate no longer drops a row when the file is unreadable, cites no line, or cites a line beyond the file's end. Counts for the affected rules can only RISE. | Every proven refutation. A line shown to sit inside a block comment or here-string is still dropped; a script shown to verify its download is still silenced. |
| The report sentence for a row this dimension reports but does not charge no longer says "scored by another dimension" when it cannot attribute the exclusion — a claim about another lens that nothing had established. It names D36's pinning dedup when that accounts for the whole exclusion, and otherwise says only that the rows are not charged separately here. | Nothing measured — a report-layer correctness fix, listed only because it ships beside the rows. |
| A **Glimmer component argument is no longer read as an unquoted HTML attribute.** `unquoted-attribute-var` assumes textual substitution into markup; `@name={{value}}` on an angle-bracket component hands the value to the component as a JavaScript value and writes nothing into the element, so the premise is false and the prescribed fix (`@link="{{true}}"`) coerces a boolean to a string. Measured by replaying **all 965** rows of this kind in the cycle-1 noise export through the compiled engine over the real corpus: **860 refuted, 105 kept**. Reach is **3 of 268 repositories (1.1 %)**, so no cross-language figure moves; but the rows are **963 of elixir's 1,522** — 63 % of that language's noise, in a **scored** dimension, and elixir is the highest of the seventeen at 45.6 % pooled. | **The rule, for every other shape.** A plain (non-`@`) attribute taking an interpolation anywhere on the line keeps its row — three measured rows of `<AccBadge title={{t '…'}} … @link={{true}}>` do — as do the 62 plain-attribute rows, the 40 bare-modifier and other shapes, and a php/wallabag **Twig** row, where substitution really is textual. Keyed on the `@arg=` syntax and a component tag name, never on the `.hbs` extension, because `express-handlebars` renders `.hbs` server-side by concatenation. |

★ **THE FIRST ROW WAS AMENDED THE SAME DAY IT WAS FILED, and the reason belongs in the record.** As first shipped
it published every site as its OWN row and charged one. Checked against §1's taxonomy rather than asserted, those
extra rows are **`redundant`** — which is noise — because "a single remediation clears both and the second adds no
separately-actionable information", and §1.1's collapse step does not reach them: it collapses same-issue-SAME-SITE
across lenses, and these are one issue at N sites. Publishing N rows for one remediation therefore publishes N−1
rows this protocol counts against the tool. The design was reverted to one row carrying every site, which is why
that row now reports **zero** movement rather than +166. The engine-side record keeps both the wrong reasoning and
the corrected reasoning, deliberately.

★ **What the corpus does and does not establish.** Over the 334-repository screen corpus **no rule's published row
count moved at all, and no rule lost a row or a repository**. Two of the four changes are **not measurable there**: the
vendoring union has zero exposure on it (336 repositories of ~6,200), and the fetch-exec rule draws zero rows on
it at all. For those two the corpus establishes only that nothing *else* moved. The engine-side record names, for
each, the population that would measure it.

★ **The sixth row's effect on elixir is stated POOLED, and pooled is not the committed number.** Removing its 860
rows takes elixir from 45.6 % to **≈ 26.7 % pooled** (denominator 3,340, derived from the published rate as
1,522 / 0.455689). The corresponding **ABN(scored)** figure is **not computed here, because it cannot be**: the noise
export is 100 % noise rows by construction and carries no denominator, and cycle-1 runs never recorded the
scored/advisory split at all. §2 commits to ABN(scored) and defines no merged figure, so the pooled estimate is
disclosed as an estimate of the wrong quantity rather than presented as the result. What is certain is the direction
and the population: 860 rows leave, all of them in a scored dimension, and none enter.

**2026-09-27 — one change to the hotspot (D15) published population.** Recorded while all seventeen languages
stood at `g2_await` with **zero passes of the 2026-08-01 round begun**, and while production ran an engine that
contains neither commit of the change, so no published result spans it.

| Changed | Not changed |
|---|---|
| A **hotspot's complexity is the most complex body its churn touched**, not the file's most complex body (D15, every modelled language). A row published because an untouched body elsewhere in the file was complex did not describe the risk of the change it counted. Measured on 35 OSS repositories, both grains, engine the only variable: **405 → 350 D15 rows**, 13 of the 17 repositories with any hotspot moved, **zero rows added and zero scores lowered**, as the construction guarantees. | **The churn window, the complexity floor, the top-10 summed score and every other D15 rule.** No row can enter; the published population can only shrink, and each surviving row's magnitude can only fall. |

★ **What the sample does and does not establish.** It is 35 of 348 repositories, the first two per corpus
directory by `sha1(name)`, fixed before any result was read, so its per-language counts are specimens, not
rates. It establishes the **direction** — no exception in 35 repositories, and the reason it holds for every
repository: a body a change touched can never be more complex than the file's worst body. Cycle-1 D15 rows were
measured at file grain; the rows that leave at body grain are not "fixed noise", and any cycle-over-cycle D15
comparison must say so.

## 5. Confidence intervals

Every published figure carries a **cluster-aware bootstrap 95 % confidence interval** as the **primary** interval —
resampling by **repository**, because findings cluster by repository and by root cause (one detector defect can emit
scores of correlated false alarms in one repository), which the independence assumption of a closed-form interval
violates.

- **False alarms per KLoC.** Each replicate draws the language's repositories with replacement and recomputes the
  whole estimate of §2.1 from them: each stratum's population N_d, its judged units and judged-false share, and the
  lines. A replicate in which a stratum has units but none of its judged units is drawn uses that stratum's
  full-sample share. A pooled figure across languages resamples within each language and sums. The primary interval
  therefore carries both the sampling of findings and the clustering by repository.
- **Recall.** Cases cluster by the repository or application they sit in; the bootstrap resamples those units. A
  **Wilson score interval** on k of n is reported alongside as a secondary, sanity figure.
- **Each stratum's judged-false share** is published in the run's data with its Wilson interval, as a diagnostic.

A claim against a bar uses the bound named in G4, never the point estimate.

## 6. Minimum exposure

- **No false-alarm figure below 300 judged units** per tool per published figure.
- **Every figure's scope** (pooled or per language) additionally requires **≥ 10 repositories** in its holdout
  slice, and **≥ 3 repositories per language**.
- **No single repository may hold more than half of a figure's lines or more than half of its estimated false
  alarms** without the figure naming it and its leave-one-out range (G3d) in the same row.
- **Recall** is published only as k of n with its interval; the number of cases and units it rests on is always
  stated, so a figure resting on few cases says so itself.
- A figure that fails its exposure floor is published as **not measurable at this exposure**, with its counts. It
  is not omitted.

## 7. Coverage is always published beside the figures

A tool that reports almost nothing raises almost no false alarms. Recall is the answer to that (§2.3), and two
further facts ship in the same row as every false-alarm figure:

- **findings per KLoC** — the units the tool published per 1,000 lines. This depends on the code as much as on the
  tool, so it is context, never a figure about the detector; it is what a reader of that code would have to read.
- **scope coverage** — which dimensions measured each repository, and which could not (for example because a
  package registry was unreachable or a language front end did not run). A dimension that did not measure a
  repository contributes no units there, and that absence is published rather than read as clean.

A silent tool never wins, and that includes us.

## 8. ★ Concentration: when one detector carries the figure

A pooled figure can be dominated by a single detector. When that happens the figure is still correct, but it is no
longer a statement about the tool as a whole — it is a statement about that detector, and publishing it as the
former would mislead in both directions.

Concentration is therefore detected **mechanically**, not by eye, per language and scope:

- Each dimension's **false alarms per KLoC** (its estimated false alarms over the language's lines) is reduced, across
  the dimensions in scope, to their **median** and **median absolute deviation (MAD)** — robust statistics, chosen
  because a mean and standard deviation are themselves distorted by the outlier being looked for.
- A dimension is an **outlier** when its modified z-score `0.6745 × (value − median) / MAD` exceeds **3.5**, and at
  least **10** of its units were judged. The floor exists because a dimension with three judged units all false is a
  coincidence, not a detector defect, and without the floor those crowd out the one that matters.
- **A published figure whose outlier carries more than 50 % of its estimated false alarms must name it** — the
  dimension, its false alarms per KLoC, its share of the figure, and what is being done about it. The outlier is
  published as a result, not smoothed away.

**MAD is the diagnostic, not the metric.** The published figure remains the pooled estimate of §2.1. A
median-per-dimension headline would quietly down-weight whichever detector is loudest, which is precisely the
arithmetic this protocol exists to prevent; and a reader experiences findings, not dimensions.

## 9. Fair, out-of-the-box, disclosed

- Every tool runs its **default configuration** — the measured experience is the buyer's first-contact experience,
  and defaults are the only setting nobody can accuse us of tuning to flatter ourselves. CCA honours no suppression
  of any kind, so nothing in a scanned repository can silence a CCA finding; a tool that reads suppressions from the
  code is measured with whatever the repository already contains, and the run says so.
- Versions and container digests are **pinned**; every checkout is identical across tools.
- **Consumption context is disclosed** (all measurements are batch, whole-repository scans at one commit; no claim
  is transferred to diff-time behaviour). A figure is meaningless unless the consumption context is stated
  alongside it.
- **A cap on findings per dimension per repository, where one applies, is declared before the cycle** and
  published with the result. An uncapped and a capped measurement are different measurements, and a capped one
  understates findings per KLoC by construction.

## 10. The reproduction package (what publishes with every measured result)

When a result clears its gates, the full run publishes into [`data/`](data/):

1. The **published draw** — seed, sampler version, the drawn set with owner / name / measured commit, recency
   strata, and every discard with its reason.
2. The **tool pins** — versions and container digests, and the exact default configuration used.
3. The **pre-registration** of §4.1, as it was published at cycle open.
4. The **raw normalized findings** each tool produced (the *output*, not the tool), and the **population**: units
   per repository and dimension.
5. The **lines** of every drawn repository at its measured commit, with the counter and its version.
6. The **dimension classification** in force for the run — which dimensions were scored and which advisory — and
   any reclassification since the previous published run (§3.1).
7. The **sample**: every sampled unit with its stratum and rank, so a reader can re-derive it from the seed.
8. The **panel**: the prompt, the excerpt rule, the rule definitions given, the model id and version, the exact
   excerpt each judge saw, every judge's raw answer with its disproof, which judges were counted, the controls
   with their known answers, and each unit's verdict (false / true / uncertain / unjudged).
9. The **audit**: the audited units, every audit verdict with its reason, and the two disagreement counts.
10. The **recall cases**: per case its source and pinned version, language, concept, mapped dimensions, found or
    missed, and the matching finding; the tool's rule-to-concept mapping; traps fired.
11. The **statistics** — recomputable from items 4–10 with [`tools/noise_stats.py`](tools/noise_stats.py),
    including both scopes, the per-dimension figures, G3d's averages and leave-one-out range, and the concentration
    analysis of §8.

The standing answer to any challenge is: **run it.**

## 11. The target, and the discipline

The 2.0 bar — **ABN(scored) below 5 %**, with its ratchet of < 5 % → < 2.5 % → < 1 % — is **withdrawn**, with the
percentage it was stated in (§2.3).

CCA's bar is **fewer than 0.1 false alarms per 1,000 lines (one in 10,000 lines) over the scored scope, in every
published language**, tested on the **upper** bound of the interval (§5, G4): a language meets the bar only when the
upper bound of its 95 % interval is below 0.1. A pooled figure never meets it for a language that does not.

The ratchet, each step a separate result as the engine earns it:

| Step | False alarms per 1,000 lines, scored | In lines of code |
|---|---|---|
| **Bar** | < 0.1 | fewer than one in 10,000 lines |
| Next | < 0.04 | fewer than one in 25,000 lines |
| **Goal** | < 0.01 | fewer than one in 100,000 lines |

The goal is stated as a goal: no published figure for any analyser that we know of reaches it today. The advisory
scope is published beside the scored figure under the same rules and is not tested against this bar (§3). Recall is
published beside both; this version sets no recall floor.

**No achieved CCA figure is stated as fact until a fresh-holdout run has been judged and audited under this
method** — until then, the target and this method are the whole claim.

## 12. Version history

**3.0.1 — clarification, no change of measure** *(17 December 2026)*. §2.1 states that test code is outside lines_r,
what a comment line is, and names the counter, `code-lines/1`. No run had been recorded under 3.0.

**3.0 — the published figures, the definition of a false alarm, and the judging.** *(17 December 2026.)*

| Changed | Not changed |
|---|---|
| **No noise percentage is published** (§2.3). The committed figures are **false alarms per 1,000 lines** of code scanned and **recall** on cases with a known answer (§2), both per language and dimension, scored and advisory apart. The judged-false share is an intermediate quantity in the data, never a headline. | That every figure carries its dimension scope, that scored and advisory are published together and never merged, and §3.1's reclassification rule. |
| **A false alarm is a claim untrue at the cited code, or a finding about code that is not the product's** (§1). The classes *opinion-not-fact*, *redundant* and *shape-irrelevant* leave the published figure, because "would a maintainer act on it?" is a question of taste that judges and careful review could not agree on (§1.1). | *Uncertain = true*; the requirement to state a concrete disproof; the evidence-defect and did-not-clear flags; summary claims recorded apart. |
| **The unit is one claim at one site**; a repeated-pattern finding counts once per named site, and the cross-lens collapse is no longer a counting step (§1.2). | Corroboration across lenses is never counted against the tool. |
| **G2: a panel of five judges, four to agree, with planted known-answer controls** replaces one machine judge anchored by human raters (κ ≥ 0.8, the three rungs, Full and Refresh runs) and the judging cascade. A published **random audit** of panel verdicts by a person replaces the human ladder. | That judging is blind to the tool, that every raw verdict publishes, and that unjudged items above 5 % void a run. |
| **The sample is stratified by (language, dimension)** and drawn by the seeded hash; false alarms per KLoC is estimated per stratum (§2.1, G2). | G1: the rotating holdout, the generated seed, the sampler, eligibility, recency strata, unvalidated languages published. |
| **G3b becomes the recall gate**: its sources, two arms, per-case publication and "recall not established" (§4 G3b). Its argument against a ratio as a headline moves to §2.3 and is carried to its conclusion. | The training discipline; the gap ledger and the other recall evidence. |
| **G3d, §5, §6 and §8 are re-expressed per KLoC**: leave-one-out and both averages over false alarms per KLoC, a bootstrap that re-estimates every stratum per replicate, exposure floors in judged units and repositories plus a lines-share check, concentration on per-dimension false alarms per KLoC. | Cluster bootstrap by repository as the primary interval; 300 / 10 / 3 exposure floors; MAD with z > 3.5 and a floor of 10; naming an outlier above 50 %. |
| **G4** is a rule for claims against a bar, no longer a 10 % publication gate; **G6** is withdrawn. **§11's target is withdrawn** and replaced by a bar in false alarms per KLoC: fewer than 0.1 per 1,000 lines, scored, per language, on the upper bound of the interval. | Pre-registration in either direction, the frozen engine, the overfitting gap, §4.2's register (kept as recorded), §9's fairness rules, §10's "run it". |

**No result has been recomputed under 3.0, because none was ever published.** No run cleared the gates of 1.0 or
2.0, and [`data/`](data/) has never held one: in this repository's history it contains only its README. Cycle 1
measured seventeen languages under 2.0 and was abandoned unpublished (§4 G2).

**2.0 — terminology, decision procedure, holdout design, and the scored/advisory split.**

| Changed | Not changed |
|---|---|
| The construct is named **audited broad-noise (ABN)**. "Effective false-positive rate" is withdrawn because it denotes an observed user-behaviour event we do not measure. | The ratio itself, its numerator and its denominator. |
| The **binding precedence order** and the collapse-then-classify sequence are stated explicitly (§1.1). | The five class boundaries. The precedence was always the intended decision procedure; it was previously left implicit, which is a clarification, not a revision. |
| The holdout is **rotating and drawn per cycle from a published generated seed** (§4 G1), replacing a once-sealed manifest. Nothing is permanently consumed. | That no published measurement runs on repositories chosen after their results were known — the property the sealed design existed to guarantee. |
| **ABN carries its dimension scope in the definition** (§2): the committed number is **ABN(scored)**, the advisory rate publishes beside it, and no merged figure is defined. §3.1 requires reclassification to be published. | The denominator's definition *within* a given scope — the arithmetic is identical, only the scope is now named. |
| §8 adds mechanical **concentration detection** and a disclosure requirement. | The published statistic remains the pooled ratio of §2. |

**Editorial note, 2026-10-28.** From this date the product this protocol measures is named CCA, the Canine Code Analyzer, and this repository carries that name (the old address redirects). Only the name changed: no rule, threshold, definition or gate of version 2.0 did.

Earlier versions of this file are in the repository history; no published result has been recomputed under 2.0
that was published under 1.0, because no result had yet cleared G2 when 2.0 was adopted.
