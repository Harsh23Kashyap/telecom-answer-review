# UI design contract

Site mode on the Vite and TypeScript starter, with the taste kit's system (system.css, system.js, motion, layout, one moment) copied into `public/assets`. No /ui single-file infra, the system cursor, fonts self-hosted through @fontsource. This is the second build (16 Dec): the findings changed, so the page changed with them. The first build's contract is in the package history; what changed and why is listed at the end.

## Audience and job

Readers: Teruko Mitamura and Eric Nyberg, the student authors of the paper, and anyone in their group who opens the link from an email. They know the paper better than we do and will check every number.

The page's one job: show what the paper set out to do and what its released files say, then what our recount and our agent runs add, and let a reader open any of the 326 evaluation questions and see the evidence for it.

Main action: Inspect the questions (it scrolls to the question bench).

The study's differing result (the share of Phi-2's errors a retrieval miss accounts for, 0.36 against the paper's "half") is marked sensitive in LOCAL_STATUS.json. So the first screen leads with the question and the paper's own counts (292 of 366 right, 37 of 74 errors with no answer-bearing chunk), and the 0.36 sits in its own section, framed as a different estimand on the same counts.

## Plan line 1 and 2 (taste kit)

1. Kind: tech (page type product, site-kind tech). The "product" is the study's own data.
2. Deal (kept from the first build, 9 Dec): hero `product`; palette `swap-pastels` with ground and surface kept and the accent replaced (below); type `fraunces` (Fraunces Variable and Figtree Variable); moment `pinned-chapters`; nav `nav-split`; footer `footer-columns`; close `close-photo` dealt again as the head row of `close-word` without the name (no photographs); rhythm `brand-band`; buttons `solid`; mark `arc`. The cool putty ground reads as the grey-blue of a printed specification page; the one warm hue marks the questions whose retrieval missed.

Changes to the deal, each for a stated reason:
- Accent. The first build's `#664947` now sits 7.7 CIEDE2000 from a later registry entry (`#60352e`). A search of every hue outside violet at 15 or more from the 53 accents in the registry window and that entry returned three mid-tones: a saturated blue-violet, a slate at OKLCH hue 279 (inside the banned violet band) and `#766069`, a dusty mauve at OKLCH hue 352 (rose), 15.2 from its nearest window entry and 17.1 from `#60352e`. `#766069` was claimed (`prt registry-claim` PASS, `registry-check` PASS) before the new markup was built.
- Links and the primary button use the accent's deeper step `#5d4c53` (palette.py brand-800), because `#766069` on the putty ground is 3.89:1, enough for marks and the focus ring but not for 16px link text. `#5d4c53` is 5.40:1 on the ground and its label `#fcf9fa` is 7.65:1 on it.
- Ink `#141414` became `#16212b` and muted `#4a5068` became `#2f3a44` (kept from the first build: a slate ink sits on the blue ground and read text clears 7:1).

## Token plan (pass 1)

| Name | Light | Dark | Job |
|---|---|---|---|
| Putty sky | `#c3d7e5` | `#121a21` | page ground |
| Mist | `#d0e0eb` | `#1a252e` | surface |
| Paper | `#eaf1f6` | `#202c36` | reading panels: charts, the open question |
| Slate ink | `#16212b` | `#dde7ee` | text, the filled "Phi-2 wrong" tile, chart axes |
| Mauve | `#766069` | `#bda8b0` | accent: the "no answer-bearing chunk" tile, chart points, focus ring, the brand band |
| Mauve deep | `#5d4c53` | `#bda8b0` | links and the primary button |
| Steel line | `#5f7183` | `#8193a3` | control borders, the outline of a right-answer tile |

Generated with `python3 $UI/resources/palette.py 766069 --out website/design/tokens` (scales, both themes, contrast report, 0 flagged). Declared pairs: `palette.json`, 32 pairs, all PASS under `prt contrast` (text 4.5:1, UI 3:1, both themes).

Chart colours, validated with the dataviz skill's `validate_palette.js` against each theme's ground: ink and mauve pass CVD separation (worst 25.4 light, 16.9 dark) and the normal-vision floor (27.5, 17.4) and contrast; they fail its lightness band and chroma floor because the palette is near-neutral on purpose. Identity is therefore never colour alone: each tile kind sits in its own labelled block, the "no answer-bearing chunk" square on a correct answer is a light mauve fill with a 2px mauve edge, apart from the solid squares of errors, and the forest uses three shapes (filled dot, ring, square). The miss and wrong tiles are 1.78:1 apart in the dark theme; they never touch (4px of ground between tiles) and are grouped and labelled, so this pair is not declared as a contrast pair.

Type: Fraunces Variable (display, weight 400, SOFT 30) for h1, h2 and the large tile counts; Figtree Variable (text, 400 and 500) for everything else. Three weights in all. Scale 1.25 from 16 (13, 16, 20, 25, 32, 40, 64); the kit's tokens set h1 and h2 per width. Body 16/26; labels 13/500 in sentence case. Reading measure 62 characters. Line heights: headings 1.1, body 1.6.

Spacing: 8, 16, 24, 32, 48, 64, 96 for everything we write; the kit's own 4 and 12 steps stay inside its CSS, and tile gaps are 4px (3px on a phone) because a tile is 9 to 22px.

Radius: `soft` (8, 12, 20); tiles 3px. One button pair, one panel recipe (paper ground, 20px radius), one link look.

Layout concept: the hero is the paper's own outcome table laid out as 366 tiles across the wrap, like a product on a stage; every later section is a left-aligned split on the 5/7 line with its figure on the right; the bench is the one section that uses the whole width.

```
1440 x 900, first screen
+--------------------------------------------------------------------------------+
| Paper Errors Method Seeds Checks     (arc) Telecom QA recheck  [Inspect the questions] |
+--------------------------------------------------------------------------------+
| h1 ColBERT telecom                      | lead: Phi-2 on the 13 best ColBERT chunks; |
|    QA, rechecked                        | 292 of 366 right, half of 74 errors missed |
|                                         | [Inspect the questions] [See the recount]   |
|--------------------------------------------------------------------------------|
| 37 no chunk | 37 retrieved | 292 right                                           |
| ##### (mauve)| ##### (ink)  | [][][][][][][][][][][][][][][][][][][][][][][][][][] |
| Control: BM25 94 of 122, ColBERT 98   key   the bench opens on question 8665      |
+--------------------------------------------------------------------------------+
```

Alignment: everything starts on the left line of the wrap; the head row's lead starts on column 9; the stage runs line to line. Nothing is centred.

Signature: the error waffle. Each of the paper's 366 questions is one tile: 37 errors with no answer-bearing chunk (mauve), 37 errors where the answer text was retrieved (ink), 292 right answers (outline), counts from `results/baseline/rescore.json` and the error file's labels. The errors section sets the 74 errors beside the 88 correct questions of the paper's 122-question sample, 13 of them also missed: the picture of why "half the errors had a miss" and "a miss accounts for 0.36 of the errors" are both true.

## Critique against the defaults (pass 2) and what changed

- Hero: the reflex is a big "0.36" with a small label. That is the default stat hero and would headline the sensitive result. Changed to the paper's own 366 outcomes, which a reader can count and which reproduce the paper's Table VIII exactly.
- The first build's hero (the 326-question decline field at temperature 0, risk ratio 1.91) is gone: 1.91 is one of 11 decodes and may appear only beside seeds 1 and 2 and the 8 sealed seeds (ruling 3), which the seeds section does with a forest of all 11.
- Colour: mauve on putty is one warm hue on a cool ground, no complementary pair, no gradient. Violet was checked by OKLCH hue, not by eye.
- The five AI looks: (1) not cream with a serif and terracotta: cool blue ground, serif only for headings; (2) not near-black with one acid accent: the dark theme is slate with a dusty mauve; (3) no broadsheet hairlines and zero radius; (4) no row of identical cards: a stage, a ledger split, a waffle pair, a pinned walk-through, a forest, the bench, a band and a disclosure column; (5) no tracked capitals, no middle-dot meta, no mono labels, no arrow on every link.
- Motion: one hero entrance, the pinned walk-through inside its own section, one user-started walk in the bench. Removed before build: a staggered tile reveal in the hero.

## Two directions for the first screen

- A (the deal): product-stage hero, head row over the 366-tile error waffle.
- B (own concept from the paper's object): a statement hero whose picture is the paper's Table VIII as a 2 x 2 (errors and correct answers against hit and miss), with the 0.36 interval as a rail.

A kept: B puts the differing estimate on the first screen, which the sensitive-finding rule forbids, and shows no questions. The first build's two renders (`design/direction-a.jpg`, `design/direction-b.png`) are kept as its record; this build's first screen is in `.site-verify/` and `shots/`.

## Sections as screens

| id | idea | picture | screens (1440 / 390) |
|---|---|---|---|
| hero | the question and what the paper's files show, with the BM25 control and the saved example | the 366-tile error waffle | 1 / 1 |
| paper | what the paper built and what reproduced from its released files | Table I recall bars beside the reported-and-recounted ledger | 1 / 2 |
| errors | the paper's half and the share a miss accounts for, on the same counts | the 74 errors beside the 88 correct sample questions, and the 0 to 1 rail with the paper's half dashed | 1 / 2 |
| method | how the agent declines at temperature 0, in three steps (the dealt moment) | the saved example's 13 ColBERT scores, its decision record, the 42 declines by reason | 2 / 2 |
| seeds | the agent's declines against ColBERT's score over 11 decodes | a forest of 11 risk ratios with the ColBERT flag at the same count and the 8-seed pool | 1 / 2 |
| bench | the application: select a question, inspect its evidence and its declines over 8 seeds, compare up to three, export a case file | the live bench | 2 / more (waived, TASTE_REVIEW.md) |
| checks | validation and reruns of every decode (brand band) | agreement bars and the rerun ledger | 1 / 2 |
| notes | application, extension, reproduction, methods and limits, evidence, sources | the 36 claims as tiles by evidence label | 1 / 2 |
| closing | the close and the footer with the two disclosure lines | the mark and the links | 1 / 1 |

## Controls and states

| Control | States |
|---|---|
| Filter chips | off, on (`aria-pressed`), count shown; no match shows "No question matches these filters." with Clear filters |
| Question rows | default, hover, focus ring, current (`aria-current`) |
| Pin | Pin to compare, Unpin this question; disabled at 3 with the reason "Up to three questions can be compared. Unpin one first." |
| Export | always enabled once data is loaded; the status line says what was saved and names the checker |
| Walk the 15 declined errors | user-started, 2.5 s a step, pausable, stops on a hidden tab, hidden under reduced motion |
| Data load | loading (`aria-busy`, one line of text), error with an explanation and Retry, success |
| Theme | follows the system; the footer toggle switches and is saved under `colbert-qa-theme` with a safe fallback |

## Motion

Hero entrance once on load (`data-enter`). The pinned walk-through moves inside its own two-screen section and is still under reduced motion and on phones. Hover: buttons step, links draw their underline, chips and rows change ground. Chart points carry native tooltips (`title`) with their values; the values are also in each chart's accessible label and in the claims list.

## Copy tone

Voice: technical-dry. Exact, not cold; sure, not loud. "We" for our work, "the paper" for theirs, model names as the paper writes them. One admission, said plainly: the agent's declines are not shown to beat ColBERT's own score (inconclusive over 8 sealed seeds). The decline rule is called what it is, a verbatim string match. House words: decline, answered, quote, chunk, miss, the released files.

Copywriting contract: primary action "Inspect the questions"; secondary "See the recount"; empty state "No question matches these filters." with "Clear filters"; load error "The saved results could not be loaded. Check the connection and press Retry."; no destructive action.

## References and the decision each informed

1. figma.com and x.ai (the taste kit's bar): one section per screen, the hero alone on the first screen.
2. Our World in Data chart pages: each chart carries its source line and a download; informed the provenance line under the bench and the export with its data hash.
3. The paper's Table I, Table IV, Table VIII and Fig. 2 (arXiv:2408.10808): reproduced numbers sit beside the paper's own, and the hero is Table VIII's split.
4. Forest plots in clinical meta-analysis reports: one row per run, interval and point, a pooled diamond at the foot; informed the seeds section.
5. The taste kit's `in-page-service.html` model: the pinned-chapters markup and its still variant.

## Changes from the first build

- Accent `#664947` to `#766069` (registry), links and button `#5d4c53`.
- Hero: decline field to the error waffle; new errors section; result section rebuilt as the seeds forest over 11 decodes; checks updated to the AMENDMENT-4 validation (3,260 of 3,260) and the seed 3 rerun; notes gained the claims-by-label figure.
- Data: `build/project_data.py` adds the 11 decodes, the 8-seed summary, the attribution and each question's decline count over the 8 sealed seeds, and skips an interim validation record once its complete record exists; `build/check_projection.py` re-derives each from its file.
- No sitemap.xml (ruling 4); robots.txt disallows all and the page is noindex.
- Storage keys unchanged: `colbert-qa-theme` and `colbert-qa-bench`.
