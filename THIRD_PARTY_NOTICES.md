# Third-party notices

## tasteskill 2.5.1 (MIT)

Source: https://github.com/leonxlnx/taste-skill, version 2.5.1, copyright (c) 2026 Leonxlnx, MIT License. The full licence text ships beside the files as `website/public/assets/LICENSE`. These files are copied unchanged into `website/public/assets/` and served as they are; the site's own design sits in `website/src/site.css`:

- `website/public/assets/layout/layout.css`
- `website/public/assets/layout/layout.js`
- `website/public/assets/moments/lib.js`
- `website/public/assets/moments/moments.js`
- `website/public/assets/moments/pinned-chapters/moment.css`
- `website/public/assets/moments/pinned-chapters/moment.js`
- `website/public/assets/motion/motion.css`
- `website/public/assets/motion/motion.js`
- `website/public/assets/system.css`
- `website/public/assets/system.js`
- `website/public/assets/ui/base.css`
- `website/public/assets/ui/ui.js`

## unslop (CC BY 4.0)

The design review in `website/UNSLOP_REVIEW.md` follows the unslop method and its references (signs, tokens) by Damir Sokolovsky, https://github.com/heydamir/unslop, licensed CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). No unslop file is copied into the site.

## Typefaces (SIL Open Font License 1.1)

- Fraunces, by Undercase Type (Phaedra Charles and Flavia Zimbardi), through the `@fontsource-variable/fraunces` package 5.3.1. SIL OFL 1.1.
- Figtree, by Erik Kennedy, through the `@fontsource-variable/figtree` package 5.3.1. SIL OFL 1.1.

The full font licence texts are served in `website/public/licenses/`, alongside the TeleQnA and page-system licences.

## Data shown on the site

- Question text, options, answers and categories: TeleQnA, https://github.com/netop-team/TeleQnA, MIT License, copyright (c) 2023 Netop-team.
- Phi-2 outcomes, ColBERT scores and human recall labels are counts and labels read from https://github.com/Alexgichamba/itu_qna_challenge at commit 8d45393. That repository has no licence; no code, chunk text or prose from it is copied, only these values (`website/build/source-extract.json`).
- The paper, Gichamba et al., arXiv:2408.10808, is CC BY 4.0; the site cites its tables by number.

## Build tools

Vite 7 and TypeScript 5 (MIT and Apache 2.0) are development dependencies and are not shipped in the built site.
