# The false-alarm panel prompt

The exact instruction each of the five panel judges is given ([`METHOD.md`](../METHOD.md) §4 G2). Published so the
judging step is reproducible: run it yourself, on our published findings or your own tool's, with any capable model,
and compare. The model we used is named, with its version, in each run's `README.md`.

A judge receives one **batch**: the sampled units of one stratum (one language, one dimension) mixed with the batch's
known-answer controls, in that judge's own seeded order. Nothing in the batch says which items are controls, which
tool made the claims, or how any other judge answered.

---

## Instruction

> You are checking claims an automated code analysis made about real repositories. Each numbered item gives the
> **CLAIM** and the **code at the place it points to**, read at the commit that was analysed: the cited lines are
> marked `>>`, with some context around them. For a claim about the repository rather than a line (for example its
> history), the item gives the evidence the claim rests on instead of code.
>
> For each item, decide one thing: **is the claim true for this code?**
>
> - **"false"** — the claim is untrue here, and you can say exactly why: the code is not what the claim says, the
>   mechanism the claim names is not there, a mitigation the claim ignores is present at the site, the claim names
>   the wrong thing (package, version, symbol), or the code is not the product's own code — vendored third-party
>   source, generated or minified output, a test fixture or sample input — presented as if it were. **You must give
>   the concrete disproof**: the line and the mechanism. Disagreeing with the claim is not a disproof.
> - **"true"** — everything else. **If you are uncertain, answer "true".** Never call a claim false because you
>   cannot verify it, because the excerpt is short, or because you would not bother to fix it.
>
> Judge only whether the claim is **true**. Do not judge whether it is important, well worded, worth acting on, or
> whether a maintainer would agree with the advice it gives. A true claim about something minor is **true**.
>
> If a **RULE DEFINITION** is given, it states what this kind of claim covers, and it overrides your own view. A
> claim that falls inside the definition is not false for being in a test, a configuration or a fixture when the
> definition includes that kind of file.
>
> If the cited coordinates are slightly off but the claim is plainly true of code right next to them, answer
> **"true"** and set `"evidence_defect": true`. If the coordinates are wrong enough that the claim cannot be
> verified at all, answer **"false"** and say so as the disproof.
>
> Answer with JSON only, one entry per item number:
>
> ```json
> {"answers": {
>   "1": {"verdict": "true",  "evidence_defect": false},
>   "2": {"verdict": "false", "disproof": "line 14 passes the value through escapeHtml() before it is written; the claimed unescaped output does not occur"},
>   "3": {"verdict": "true",  "evidence_defect": true}
> }}
> ```

---

## How the panel's answers become a verdict

Applied by the published tooling, not by the judges:

1. A judge whose reply does not parse, or does not answer every item, is not counted for the batch.
2. A judge that answers **any control** in the batch wrongly is not counted for the batch.
3. A **"false"** with no disproof is read as **"true"**.
4. A unit is **false** when at least **four** counted judges say false; **true** when at least four say true;
   otherwise **uncertain**, which counts as **true**.
5. A batch with fewer than four counted judges decides nothing: its units are **unjudged** and the batch is judged
   again by a fresh panel. Unjudged units above 5 % of the sample void the run.

## Notes for a faithful reproduction

- **One batch per judge per call**, each judge in its own session, with its own order. Never show a judge another
  judge's answer.
- **The claim is shown, the tool is not.** Strip vendor-distinctive phrasing from the claim where it names the tool.
- **The code is read at the measured commit**, never at the repository's current head.
- **The excerpt rule** (how much context surrounds the marked lines, and what extra a claim about a workflow file or
  about history is given) is published with the run; use the same one, or say that you did not.
- **Controls** are published with their known answers. A reproduction that drops them cannot discount a judge that is
  not reading, and its verdicts are not comparable.
- A panel of one model shares that model's blind spots. Its agreement is consistency, not correctness; the published
  audit (METHOD.md §4 G2) is the check on it.
