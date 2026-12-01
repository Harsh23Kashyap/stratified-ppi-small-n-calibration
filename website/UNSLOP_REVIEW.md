# Unslop review

Review of the built site against the signs list of Unslop by Damir Sokolovsky (CC BY 4.0, read at commit 620163e). Done on 1 Dec 2026 by looking at the QA screenshots as images, then fixing and rerunning QA.

## What was looked at

From `qa/screenshots/`: `desktop-home.png` (cropped to the first 900 px to judge the first screen), `desktop-dark.png`, `desktop-expanded.png` (in four crops), `tablet-text-200.png`, `phone-text-250.png` (in seven crops) and two step shots, `step-compare-with-a-second-system.png` and `step-step-through-the-gauge-and-pause.png`. The crops were made with Pillow into `qa/review/` and deleted after the review.

## Direction used

The five lines are in `UI-SPEC.md`: a study page for one question at 50 labels; exact, candid, unhurried; a calibration bench; the gauge as the one rich moment; the spread bracket as the signature.

## Signs, group by group

| Group | Found on the first look | Done |
|---|---|---|
| Surfaces and color | None of the listed signs: no gradients, glows, blobs, glass or neon borders. Hairlines are the text colour at 10 percent. One accent (plum) marks the stratified interval, the two primary buttons, the selected card and the selected strip mark. | Kept |
| Type | Headings at 500, no uppercase tracked labels, no italic, tabular figures. Weight 600 appears on gauge row names, table headers, control labels and the three bold lead-ins. | Kept 600 for these labels only (rare emphasis); body stays 400 |
| Icons | No emoji and no icon font. The disclosure chevron is two CSS borders in the secondary text colour. | At 200 percent text the chevron stayed 8 px and looked like a stray mark, so it is now sized in em |
| Spacing | Steps of 4 throughout (8, 12, 16, 24, 32, 48). Sibling cards share one padding. | Kept |
| Copy | No exclamation marks, greetings, hype words or trailing periods on labels and buttons. Two captions said more than they meant: a table caption ended in "in the explorer", and the sources line claimed every sentence with a number is a claim, although headings also carry numbers. | The caption now names only the setting (the region name keeps the explorer note for screen readers), and the sources line says "each result sentence" |
| Components | No pills or badges. One accent per chart: PPI++ in graphite, the stratified interval in plum, the gap-by-n bars in graphite. The explorer has two equal cards side by side. | Kept the pair: it is the comparison itself, on one shared scale |
| Landing first screen | No badge above the headline; the headline uses the study's own nouns; an asymmetric split with the gauge as the visual. The first screen carries three buttons: Step through the gauge, Reset and the action. | Kept: the first two are playback controls inside the figure, and the one action is "Open this system in the explorer" |
| Visuals | One visual on the first screen, drawn from claim values only. | Kept |
| Motion | No loops, no entrance animation. Transitions only on transform, opacity, background and border colour, 150 to 200 ms ease-out; playback is user-started, four steps, pauses on a hidden tab, and is replaced by the final state under reduced motion. | Kept |
| Template look | The neutral ramp is tinted toward a cool grey bench, not pure grey; the type pair is not Inter. | Kept |

## Fixes made from the screenshots

1. Mid-word breaks at 250 percent on a phone: "AttributedQA" split as "AttributedQ / A" in the title and the question. The title's minimum size went from 1.5rem to 1.375rem, the question and the section headings now size with `clamp()` and come out smaller on narrow screens, and the break no longer happens (checked in the next `phone-text-250.png`).
2. The 250 percent phone page was 18,924 px tall, past the 16,384 px a single Chrome capture can hold, so the screenshot repeated the top of the page after the first disclosure. The three scope statements moved from the visible paper section into the top of their disclosures, the legend text got shorter and body line height went from 1.6 to 1.55. The page is now 15,675 px and the capture shows every section once, down to the footer.
3. Automatic hyphenation split claim text, evidence labels, the action button and the footer ("in-terval", "imple-mented", "sys-tem", "af-filiated"). Claim text, evidence labels, buttons, summaries and the footer now use manual hyphenation only.
4. The legend's bracket key sat alone at the end of a line with its text on the next. Each key and its text are now one unit, and the text is shorter ("Bar: mean stated width", "Bracket: 2 x 1.96 x RMSE").
5. On the desktop first screen the saved example and its action fell below 900 px. The value table left the first-screen card (the explorer keeps tables), C2 moved into the finding column, the saved example moved under the gauge, and the title fits one line at 1440 px. The figure got its own h3 heading, so the ratio definition (C6) sits under a heading about the 18-system mean at 50 labels rather than under the control's heading.
6. The legend and status line were checked in dark mode: the PPI++ bar is light graphite and the stratified bar light plum on the dark surface, and every pair in `palette.json` passes (`prt contrast`).

## Left as is, with the reason

- The digits of Atkinson Hyperlegible Next have a slashed zero. It reads a little like a code face, but the face was chosen for telling 0 from O at small sizes in a page made of figures.
- The evidence label under every claim repeats "separately implemented local validation; clean rerun" many times. It stays, because each claim's label is part of what the page promises.

## QA after the review

`cd toolkit/qa && node qa.mjs <package>` passed with every check after these fixes, including both Lighthouse runs (localhost lab). The first run, before any fix, failed 6 checks (duplicate landmark names in the expanded state, two visually hidden lines counted as squeezed text, and the explorer's selects overflowing at 250 percent); it is kept in `qa/history/` with the later runs.

## Accent change after the review

The table and the fixes above were written for the plum build. Later on 1 Dec 2026 the accent moved from plum (#6e3b5e, dark #d4a3c3) to olive (#59541a, dark #bbb27a), because a design registry entry added at 09:07 sat 9.0 CIEDE2000 from plum, under the minimum of 15. `UI-SPEC.md` lists the new distances. No markup, copy or layout changed. The two font license files moved into one folder per font, which changes nothing on the page.

After the rebuild and a QA rerun, the 18 new screenshots were compared with the plum-build copies, which are kept in `qa/history/screenshots-plum-build/`. All 18 have the same pixel size as before. Sixteen differ in 0.07 to 3.6 percent of their pixels. The other two, `step-select-another-system.png` and `step-compare-with-the-mean-again.png`, are viewport shots taken while the explorer is still scrolling into view, so the two runs caught different scroll positions. Shifted by 114 and 32 px, they differ in 0.34 and 0.85 percent of pixels.

Looked at as images: the first 900 px of `desktop-home.png` and `desktop-dark.png`, `step-reset-the-gauge.png`, `step-select-another-system.png`, `step-compare-with-a-second-system.png`, four crops of `desktop-expanded.png` (reproduction, extension, explorer, methods and limits), `phone-404-250.png`, and crops of `phone-home.png` and `phone-text-250.png` around the gauge. The olive bar stands apart from the graphite PPI++ bar in both colour schemes, the dashed shortfall is olive, and the accent marks the primary buttons, the selected card's border, the selected strip mark and the 404 link. No sign from the Unslop list appeared. The crops were deleted after the review.

QA rerun: 44 of 44 checks passed, and `prt contrast` passes all 28 pairs (the lowest accent pair is olive text on the page, 7.09). Lighthouse (localhost lab): mobile performance 99, accessibility 100, CLS 0.0004; desktop 100, 100 and 0.0002. The plum-build report moved to `qa/history/` with the earlier runs.

Unslop is by Damir Sokolovsky (https://x.com/heydamir), CC BY 4.0. Credit is also in `../THIRD_PARTY_NOTICES.md`.
