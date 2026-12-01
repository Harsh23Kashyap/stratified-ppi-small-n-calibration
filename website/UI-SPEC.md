# UI spec: stratified PPI at 50 labels

Written before any markup. The research object sets the direction: a confidence interval whose stated width can be laid against the real spread of its own estimates. The study's endpoint, the width calibration ratio, is exactly that comparison (mean width over 2 x 1.96 x RMSE), so the page draws it.

## Audience and job

- Readers: Professor Cohen and readers who know prediction-powered inference, plus a reviewer checking whether the claims hold.
- Job of the page: in one screen, say what was asked, what was found at 50 labels over 18 systems, what the control gave and show one saved system. Below, the paper half (what it set out to do, its method, our reproduction) and our half (the extension and a per-system explorer with an export that a checker accepts).
- Every sentence with a number is a claim from `claims.json`, shown verbatim with its id and evidence label. Each sits under a heading that names its own setting (number of labels, cohort or single system, design).

## Direction

- Product: a study page that measures whether stratified PPI's narrower interval at 50 human labels on AttributedQA is real precision, with an explorer for each of the 18 systems.
- Character: exact, candid, unhurried.
- World: a calibration bench. An interval is held against a reference spread the way a gauge block is held against calipers; an olive ink for the interval being checked, graphite for the reference, a cool grey bench surface.
- Moments: (1) the first-screen gauge, two interval bars over their real-spread brackets for the 18-system mean; (2) the explorer's gauge pair for one selected system and its place on a strip of all 18 gaps.
- Signature: the spread bracket. A thin graphite bracket marks 2 x 1.96 x RMSE behind each interval bar, and the bar's fill stops where the stated width ends. It appears on every interval drawing and nowhere else.

## Type pairing

- Headings: Newsreader (variable, weights 400 and 500), a text serif with a calm, bookish voice for questions and section titles. OFL 1.1, bundled through `@fontsource-variable/newsreader`.
- Text, labels and figures: Atkinson Hyperlegible Next (400 and 600), drawn for legibility at small sizes, which matters for dense numbers and for 200 and 250 percent text. OFL 1.1, bundled through `@fontsource/atkinson-hyperlegible-next`. Figures use `font-variant-numeric: tabular-nums`.
- No mono data labels, no uppercase tracked labels, no italic for emphasis. Heading sizes from a 1.25 scale: 16, 20, 25, 32, 40 px; body 17 px with line height 1.6; measure capped at 68ch.

## Palette with contrast

One cool graphite ramp with a slight green-grey cast (the bench), one olive accent. Values and every text and line pair, light and dark, are in `palette.json`; `python3 -m prt contrast website/palette.json` checks them (QA runs it).

| Role | Light | Dark |
|---|---|---|
| Page | #f4f5f3 | #15181a |
| Raised surface | #ffffff | #1d2124 |
| Primary text | #1d2124 | #e7e9e8 |
| Secondary text | #454c52 | #bfc5c7 |
| Muted text | #5a6268 | #a1a8ab |
| Hairline and bracket | #737b81 | #7d868b |
| Accent (olive): stratified interval, primary action, selection | #59541a | #bbb27a |
| PPI++ bar (graphite) | #454c52 | #bfc5c7 |

Accent CIEDE2000 distance from the five registry entries it is compared with: 21.8, 36.7, 20.7, 50.6 and 45.8, against a minimum of 15 (checked with `prt registry-check`). From the graphite PPI++ bar it is 24.7. Three accents came first. Brass (#8c5a0b) failed the check at 4.6 from one entry. Ink blue (#2d5f86) passed until a later entry (#1f5fa8) registered within 4.6 of it. Plum (#6e3b5e, dark #d4a3c3) passed, and the site was built and checked with it, until a later entry (#8a2153) registered within 9.0 of it. Olive came from a search over muted dark inks for distance from every entry and from graphite. No gradients, glows, coloured shadows or blobs. Borders are hairlines; surfaces step by tone.

## Spacing

4 px grid. Steps used: 4, 8, 12, 16, 24, 32, 48, 64. Inside a group 8 to 12, between groups 24 to 32, between sections 48. Card padding 24 (16 under 40rem). Controls at least 44 px tall.

## Layout archetype

A gauge band under a left-aligned question. The first screen is one column of reading width on the left (question, paper line, finding, control) with the gauge on the right taking about half the width on desktop; on tablet and phone the gauge follows the finding. The saved example sits below as a single row: its claim, a small gauge, and the one action, "Open this system in the explorer". After the first screen, six disclosures in reading order: the paper and our reproduction, the extension, the explorer (application), methods and limits, evidence, sources and licenses. Inside each, h3 headings name the setting of the claims below them.

## Signature visualisation

The gauge, drawn in inline SVG from claim values only:
- For each interval (PPI++ in graphite, stratified in olive) a horizontal bar whose length is its mean stated width.
- Behind it, the spread bracket: length 2 x 1.96 x RMSE of the same method, in hairline graphite with end ticks.
- To the right, the ratio as text (claim value). The visual gap between bar end and bracket end is the miscalibration; at 50 labels the olive bar stops well short of its bracket.
- No axis numbers, no grid; one shared scale per drawing so the two intervals compare directly. A text table equivalent sits below each drawing for screen readers and for print.
- The explorer adds a strip: 18 marks for the 18 systems' gaps, placed between the cohort minimum and maximum given in C7; the selected system's mark is olive, the comparison's is outlined.

## Control states

- Buttons: rest (surface with hairline), hover (one tone step, pointer devices only), focus-visible (3 px outline in primary text colour, 2 px offset), pressed (`aria-pressed`, accent hairline and accent text), disabled (muted text, not used for primary paths).
- Select: native `<select>` with the same focus ring; the chosen system is announced in a polite live region.
- Disclosures: native `<details>` with a summary row of 44 px or more; the open state shows a rotated chevron drawn in CSS borders, no icon font.
- Loading: `aria-busy="true"` status line "Loading saved results"; error: an explained message and a Retry button; empty states are not reachable because the data are fixed.
- Export: one button, "Download this comparison (JSON)", with a status line naming the file and the checker command after download.

## Motion

- One user-started playback on the first-screen gauge: "Step through the gauge" walks four steps (both brackets, the PPI++ bar, the stratified bar, the gap) at 1.2 s per step, then stops. Play and Pause share one button; Reset returns to step 1. It pauses when the tab is hidden.
- Under `prefers-reduced-motion: reduce` the play controls are hidden and the gauge shows its final state at once.
- Transitions only on `transform` and `opacity` (bars scale on x from their left edge), 200 ms ease-out. No looping, no entrance animations, no parallax.

## Copy tone

Plain statements, sentence case, no exclamation marks, no hype words, no em or en dashes. Labels and buttons end without a period. Claims keep their own periods and are shown exactly. Each claim carries its id and evidence label in muted text, so a reader can trace it in `CLAIMS.md`. Sensitive values (coverage of the published form and every RTR-10 value) appear only in the methods and limits disclosure, next to the setup claims.

## References used and the decision each informed

1. Unslop by Damir Sokolovsky (`references/signs.md`, CC BY 4.0, commit 620163e): the direction in five lines, one accent used once or twice per screen, weights 400 to 600, sentence-case labels and the final sign-by-sign review in `UNSLOP_REVIEW.md`.
2. The /ui skill's design-lead method and colour rule: a token plan critiqued against the defaults before code. It ruled out the cream-serif-terracotta and near-black-acid-accent looks and steered the accent to a muted ink (plum first, olive after the registry change) rather than an electric purple or blue.
3. The paper's own Figure 2 (interval width against n for classical, PPI++ and StratPPI): the decision to show width as horizontal length on one shared scale, with PPI++ as the reference series in a neutral colour.
4. WCAG 2.2 contrast and target-size rules (4.5:1 text, 3:1 lines and controls, 44 px targets) as enforced by the toolkit QA: the palette values above and the control sizes.
5. Atkinson Hyperlegible Next's design brief from the Braille Institute (distinct letterforms at small sizes): the choice of text face for a page made mostly of figures.
