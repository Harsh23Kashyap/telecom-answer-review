# Unslop review, second build (16 Dec)

Method: unslop by Damir Sokolovsky (https://github.com/heydamir/unslop, CC BY 4.0), read from `$UI/unslop/GUIDE.md`, `references/signs.md` and `references/tokens.md`; credited in THIRD_PARTY_NOTICES.md. Scored against `$UI/app/slop_check.md` from the `.site-verify` section shots (desktop light and dark, mobile light) and the taste `shots/` tiles.

Audit verdict before the passes: light slop (polish mode). The page already had one system, one accent and no effects; the signs found were a chart drawn from HTML tiles that misaligned at the edges, three thin agreement bars standing in for a visual, a 3px gap off the scale, chart labels that shrank to about 7px on a phone, and headings without a named thing. Direction is taken from the existing brand, not reinvented.

## Direction

- Product: a recount of a ColBERT and Phi-2 telecom QA paper from its released files, with an agent run that tests whether declines flag Phi-2's errors, for the paper's authors.
- Character: exact, dry, patient.
- World: a printed 3GPP specification and a lab notebook of counts: grey-blue paper, slate ink, one stamped mauve mark.
- Moments: the 366-square error waffle on the first screen; the forest of 11 decodes.
- Signature: the mauve square for "no answer-bearing chunk", used for the same meaning in the hero, the errors waffles and the bench's recall row.

## The nine passes

1. Spacing: every gap from 8, 16, 24, 32, 48, 64, 96 (the kit's 4 and 12 inside its own CSS); the one off-scale 3px gap fixed to 4px; `slop_scan.py` 0 signs.
2. Color: one tinted neutral ramp (putty, mist, paper, slate), one accent `#766069` for one meaning, its deep step `#5d4c53` for links and the button, the brand band on `#493b41`. No gradients, glows or coloured shadows. 32 declared pairs pass.
3. Icons: none added. The kit's mark and the drawn menu glyph only; no emoji.
4. Copy: headings name a count or a thing ("The paper's 5 figures", "all 11 decodes"); the decline rule is called a verbatim string match; one admission (not shown to beat ColBERT's score); no exclamation marks; humanizer scan found no critical or high tells, so the copy was left as written.
5. Type: Fraunces 400 for h1, h2 and the waffle counts, Figtree 400 and 500 for the rest; no tracked capitals, no italic; tabular figures in tables.
6. Layout: every split's right column on column 7 (x 732), text first in the left column; the hero head row over a full-width stage.
7. Details: one radius family (soft 8, 12, 20; squares 3); chart points carry native tooltips; the reproduction ledger becomes one block per figure on a phone, each value named.
8. Visuals: the waffles, the recount chart, the attribution rail, the forest and the agreement chart are SVG drawn from `data.json`, each with a phone layout drawn at 342 units so labels stay at 11 to 13px.
9. Motion: the hero enters once, the pinned walk-through moves inside its own section, the bench walk is user-started and finite; nothing loops.

## Slop check (T1 to T18), after the passes

| Tell | Score | Where | Note |
|---|---|---|---|
| T1 concept | 9 | hero | 366 squares in the paper's own split; swapping the name for another study breaks it |
| T2 AI palette | 9 | all | Putty and mauve; not cream with terracotta, not purple, not neon |
| T3 effects | 10 | all | No gradients, glows or glass |
| T4 accent sprawl | 9 | all | Mauve marks one meaning plus the primary action |
| T5 hierarchy | 8 | hero, seeds | One focal point a screen; the forest's left column is quieter text |
| T6 card kit | 9 | checks, notes | Open text beside charts; one panel recipe |
| T7 template layout | 8 | hero | Product-stage head row over data, not a centred stack |
| T8 spacing drift | 9 | all | Scale only; 0 scanner signs |
| T9 type noise | 9 | all | Two families, three weights |
| T10 icons | n/a | | No icons beyond the kit's mark |
| T11 shape | 9 | all | One radius family |
| T12 template copy | 8 | all | Plain nouns and counts; one admission |
| T13 platform misses | 8 | phone | Targets 44px; skip link first; the kit's phone action bar |
| T14 stock illustration | n/a | | No illustration |
| T15 decorative data | 9 | charts | Each chart answers one question from a results file |
| T16 happy path only | 8 | bench | Loading, error with Retry, empty filter state, disabled pin, paged list |
| T17 motion | 8 | hero, method | Entrance once, scroll moment in its own section, finite walk |
| T18 low contrast | 9 | all | Measured: body text 7:1 or more, controls 3:1 or more, both themes |

Verdict: PASS (every tell 8 or more, no B tell under 8), one round.

## Self-check judgement rows

- Reading measure: paragraphs capped at 62 characters (`.measure`, `max-width: 62ch`).
- Type floor: 13px in HTML; phone chart labels about 11px (SVG drawn at 342 units in a 294px panel), stated as a limit.
- Hover is a bonus: every control works by click and keyboard; tooltips repeat values that are also in the accessible labels and claims.
- UI states: loading, error with Retry, empty filters, disabled fourth pin, export status line.
- Edge cases (references/edge-cases.md, the rows that apply): long question text wraps in the list and detail; 200% and 250% text checked by toolkit QA; storage denied and corrupt preferences handled; reduced motion hides the walk and shows every chart.

## Final lines, after the last fix, in order

Last fix: the phone recount chart rows (16 Dec, 03:40 UTC build). Then, in order:

1. `python3 $UI/scripts/slop_scan.py website/src website/index.html`: `0 signs (0 gating *)`, no gating hit.
2. `node $UI/site/verify.mjs --project website --min-seo 60 --out website/.site-verify`: `[verify] FAIL: 1 failures, 1 warnings`. The one failure is `/sitemap.xml returns HTTP 404`: orchestrator ruling 4 (16 Dec) says the site ships with no sitemap.xml, and verify.mjs has no option to skip that check, so it stays. Every other check passes: Lighthouse mobile 99/100/100, desktop 100/100/100, SEO 66 by the deliberate noindex; axe, console, overflow and images ok in all six combos. The warning: the skip link targets `#top` (the taste kit's `main id`), not `#main`.
3. `taste.sh gate dist/index.html`: `GATE: PASS` (round 2 of the final gate build, 3 waivers shown in TASTE_REVIEW.md). A later call on the same build prints `GATE: OFF (no build active)`, since a PASS closes the build.
4. `node qa.mjs <package>`: `QA PASS: 48 passed, 0 failed`.

So three of the four are green; verify.mjs is red on the sitemap only, by ruling.
