import "@fontsource-variable/newsreader/wght.css";
import "@fontsource/atkinson-hyperlegible-next/latin-400.css";
import "@fontsource/atkinson-hyperlegible-next/latin-600.css";
import "./base.css";
import "./site.css";
import { loadData, type Claim, type StudyData, type SystemCase, type Values } from "./data";
import { readPrefs, writePrefs } from "./prefs";
import { Playback, reducedMotion } from "./playback";
import { downloadJson } from "./export";

const PREFS_KEY = "stratppi-site-prefs";
// C6: the width calibration ratio divides mean width by 2 x 1.96 x RMSE, so the bracket is drawn at that length.
const SPREAD = 2 * 1.96;
const MEAN = "mean";

const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;

type Child = Node | string | null | undefined | false;

function h<K extends keyof HTMLElementTagNameMap>(tag: K, attrs: Record<string, string> = {}, ...children: Child[]): HTMLElementTagNameMap[K] {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
  for (const c of children) if (c) el.append(c);
  return el;
}

let claims = new Map<string, Claim>();

function claim(id: string, extraClass = ""): HTMLElement {
  const c = claims.get(id);
  if (!c) throw new Error(`claim ${id} missing from data.json`);
  return h("div", { class: `claim ${extraClass}`.trim(), "data-claim": id },
    h("p", { class: "claim-text" }, c.text),
    h("p", { class: "claim-meta" }, `${c.id}, ${c.label}`));
}

function subsection(title: string, ...children: Child[]): HTMLElement {
  return h("section", { class: "sub" }, h("h3", {}, title), ...children);
}

function disclosure(id: string, title: string, ...children: Child[]): HTMLDetailsElement {
  return h("details", { id, class: "disclosure" }, h("summary", {}, h("span", { class: "summary-text" }, title)), h("div", { class: "disclosure-body" }, ...children));
}

interface GaugeRow { key: "ppi" | "strat"; name: string; width: string; rmse: string; ratio: string }

function rowsFor(v: Values): GaugeRow[] {
  return [
    { key: "ppi", name: "PPI++", width: v.width_ppi, rmse: v.rmse_ppi, ratio: v.ratio_ppi },
    { key: "strat", name: "Stratified (StratPPI)", width: v.width_strat, rmse: v.rmse_strat, ratio: v.ratio_strat },
  ];
}

function scaleFor(...sets: Values[]): number {
  let m = 0;
  for (const v of sets) for (const r of rowsFor(v)) m = Math.max(m, Number(r.width), SPREAD * Number(r.rmse));
  return m * 1.04;
}

function pct(x: number, scale: number): string {
  return `${Math.min(100, (100 * x) / scale).toFixed(2)}%`;
}

// The signature: each interval's stated width as a bar, laid over a bracket at 2 x 1.96 x RMSE of the same estimates.
function gauge(v: Values, scale: number, label: string, id?: string): HTMLElement {
  const rows = rowsFor(v).map((r) => {
    const bar = Number(r.width), spread = SPREAD * Number(r.rmse);
    return h("div", { class: `g-row g-${r.key}` },
      h("p", { class: "g-label" }, h("span", { class: "g-name" }, r.name), h("span", { class: "g-ratio" }, `ratio ${r.ratio}`)),
      h("div", { class: "g-track", "aria-hidden": "true" },
        h("span", { class: "g-bracket", style: `width:${pct(spread, scale)}` }),
        h("span", { class: "g-bar", style: `width:${pct(bar, scale)}` }),
        h("span", { class: "g-short", style: `left:${pct(bar, scale)};width:${pct(Math.max(0, spread - bar), scale)}` })));
  });
  const attrs: Record<string, string> = { class: "gauge", role: "img", "aria-label": label, "data-step": "3" };
  if (id) attrs.id = id;
  return h("div", attrs, ...rows);
}

function valueTable(v: Values, caption: string, ids: string, region = `Table: ${caption}`): HTMLElement {
  const rows = rowsFor(v).map((r) => h("tr", {}, h("th", { scope: "row" }, r.name), h("td", {}, r.width), h("td", {}, r.rmse), h("td", {}, r.ratio)));
  return h("div", { class: "scroll-region", role: "region", "aria-label": region, tabindex: "0" },
    h("table", { class: "values" },
      h("caption", {}, `${caption} (${ids})`),
      h("thead", {}, h("tr", {}, h("th", { scope: "col" }, "Interval"), h("th", { scope: "col" }, "Mean width"), h("th", { scope: "col" }, "Root mean squared error"), h("th", { scope: "col" }, "Width calibration ratio"))),
      h("tbody", {}, ...rows)));
}

function legend(): HTMLElement {
  return h("p", { class: "g-legend" },
    h("span", { class: "legend-item" }, h("span", { class: "key key-bar", "aria-hidden": "true" }), "Bar: mean stated width"),
    h("span", { class: "legend-item" }, h("span", { class: "key key-bracket", "aria-hidden": "true" }), "Bracket: 2 x 1.96 x RMSE"));
}

const STEPS = ["the real-spread brackets", "the PPI++ interval", "the stratified interval", "the part of its bracket the stratified interval leaves uncovered"];

function firstScreen(data: StudyData): HTMLElement {
  const mean = data.application.mean.values;
  const g = gauge(mean, scaleFor(mean), "Mean over the 18 systems at 50 labels: the PPI++ bar nearly fills its bracket; the stratified bar stops well short of its own", "cohort-gauge");
  const play = h("button", { id: "play", type: "button", "aria-controls": "cohort-gauge" }, "Step through the gauge");
  const reset = h("button", { id: "reset", type: "button", "aria-controls": "cohort-gauge" }, "Reset");
  const playState = h("p", { id: "playstate", class: "playstate", "aria-live": "polite" }, "Showing all four steps");
  let state: "idle" | "playing" | "paused" | "done" = "idle";
  const pb = new Playback(STEPS.length, 1200, (i) => {
    g.dataset.step = String(i);
    if (state === "playing") playState.textContent = `Step ${i + 1} of ${STEPS.length}: ${STEPS[i]}`;
  }, (s) => {
    state = s;
    if (s === "playing") { play.textContent = "Pause"; playState.textContent = `Step ${Number(g.dataset.step) + 1} of ${STEPS.length}: ${STEPS[Number(g.dataset.step)]}`; }
    if (s === "paused") { play.textContent = "Resume"; playState.textContent = `Paused at step ${Number(g.dataset.step) + 1} of ${STEPS.length}`; }
    if (s === "done") { play.textContent = "Step through the gauge"; playState.textContent = `Step ${STEPS.length} of ${STEPS.length}: ${STEPS[STEPS.length - 1]}`; }
  });
  play.addEventListener("click", () => {
    if (state === "playing") { pb.pause(); return; }
    if (state === "idle" || state === "done") pb.jump(0);
    pb.play();
  });
  reset.addEventListener("click", () => { pb.reset(); playState.textContent = `Paused at step 1 of ${STEPS.length}`; });
  const controls = h("div", { class: "playback" }, play, reset, playState);
  const syncMotion = () => { const r = reducedMotion.matches; play.hidden = r; reset.hidden = r; if (r) { pb.pause(); g.dataset.step = "3"; playState.textContent = "Showing all four steps"; } };
  reducedMotion.addEventListener("change", syncMotion);
  syncMotion();

  const open = h("button", { id: "open-example", type: "button", class: "primary" }, "Open this system in the explorer");
  open.addEventListener("click", () => openExplorer("LLM-as-retriever"));
  const explore = h("button", { id: "open-study-explorer", type: "button", class: "primary" }, "Compare the saved systems");
  explore.addEventListener("click", () => openExplorer("LLM-as-retriever"));
  return h("div", { class: "first" },
    h("section", { class: "first-grid wrap", "aria-labelledby": "q-head" },
      h("div", { class: "first-text" },
        h("p", { class: "study-scope" }, "50 human labels · 18 saved systems"),
        h("h2", { id: "q-head", class: "result-heading" }, "Narrower intervals, similar estimation error"),
        claim("C2", "claim-lead"),
        h("dl", { class: "result-metrics", "aria-label": "Mean width calibration ratios at 50 labels" },
          h("div", {}, h("dt", {}, "PPI++"), h("dd", {}, mean.ratio_ppi)),
          h("div", {}, h("dt", {}, "Stratified PPI"), h("dd", {}, mean.ratio_strat))),
        h("p", { class: "metric-definition" }, "Width ÷ (2 × 1.96 × RMSE). Inspect how the stated widths compare with repeated-run spread."),
        h("p", { class: "action opening-action" }, explore),
        disclosure("research-question", "Read the full research question", claim("C1", "claim-question")),
        disclosure("endpoint-details", "Exact endpoint, uncertainty and control",
          claim("C5"), claim("C7"),
          h("h3", {}, "The control: the same labels and autorater scores"), claim("C4"))),
      h("div", { class: "first-side" },
        h("figure", { class: "first-gauge" },
          h("figcaption", {}, h("h3", { class: "fig-title" }, "Stated width against real spread: mean of the 18 systems at 50 labels")),
          g, legend(), controls, claim("C6")),
        h("section", { class: "example", "aria-labelledby": "ex-head" },
          h("h2", { id: "ex-head" }, "One saved system at 50 labels: LLM-as-retriever"),
          claim("C8"),
          h("p", { class: "action" }, open)))));
}

function scope(label: string, text: string): HTMLElement {
  return h("p", { class: "scope" }, h("strong", {}, `${label} `), text);
}

function gapByN(): HTMLElement {
  const c = claims.get("C11")!;
  const pairs: [string, string][] = [];
  for (let i = 0; i + 1 < c.display_values.length; i += 2) pairs.push([c.display_values[i + 1], c.display_values[i]]);
  const max = Math.max(...pairs.map(([, gap]) => Number(gap))) * 1.05;
  const rows = pairs.map(([n, gap]) => h("tr", {}, h("th", { scope: "row" }, `n = ${n}`),
    h("td", { class: "bar-cell" }, h("span", { class: "hbar", style: `width:${pct(Number(gap), max)}`, "aria-hidden": "true" })), h("td", {}, gap)));
  return h("div", { class: "scroll-region", role: "region", "aria-label": "Gap by number of labels, 18 systems", tabindex: "0" },
    h("table", { class: "gapn" }, h("caption", {}, "Mean gap, PPI++'s ratio minus the stratified interval's, 18 systems (C11)"),
      h("thead", {}, h("tr", {}, h("th", { scope: "col" }, "Labels"), h("th", { scope: "col" }, h("span", { class: "visually-hidden" }, "Bar")), h("th", { scope: "col" }, "Gap"))),
      h("tbody", {}, ...rows)));
}

function sourcesList(): HTMLElement {
  return h("ul", { class: "sources" },
    h("li", {}, "Paper: Fisch, Maynez, Hofer, Dhingra, Globerson and Cohen, \"Stratified Prediction-Powered Inference for Hybrid Language Model Evaluation\", NeurIPS 2024, arXiv 2406.04291, read in full from version 2."),
    h("li", {}, "Data: AttributedQA human ratings and AutoAIS scores (google-research-datasets/Attributed-QA, ratings.zip), Apache License 2.0."),
    h("li", {}, "Reference code: ppi_py (MIT) for the classical and PPI++ intervals. The authors released no StratPPI code, so it was reimplemented from the paper."),
    h("li", {}, "Fonts: Newsreader and Atkinson Hyperlegible Next, SIL Open Font License 1.1, bundled through Fontsource."),
    h("li", {}, "Design review: the Unslop checklist by Damir Sokolovsky, CC BY 4.0."),
    h("li", {}, "Claims: each result sentence on this page is quoted from claims.json, where tools/check_claims.py recomputes every number in it from the cited result file."));
}

// Explorer (the application)
let data!: StudyData;
let selectEl!: HTMLSelectElement;
let compareEl!: HTMLSelectElement;
let explorerEl!: HTMLDetailsElement;
let renderExplorer: () => void = () => {};

function bySystem(name: string): SystemCase | undefined {
  return data.application.systems.find((s) => s.name === name);
}

function openExplorer(name: string): void {
  if (bySystem(name)) selectEl.value = name;
  if (compareEl.value === selectEl.value) compareEl.value = MEAN;
  renderExplorer();
  explorerEl.open = true;
  explorerEl.scrollIntoView({ block: "start", behavior: reducedMotion.matches ? "auto" : "smooth" });
  selectEl.focus({ preventScroll: true });
}

function explorer(): HTMLDetailsElement {
  const systems = data.application.systems;
  const prefs = readPrefs(PREFS_KEY, { system: "LLM-as-retriever", compare: MEAN });
  const initial = bySystem(String(prefs.system)) ? String(prefs.system) : "LLM-as-retriever";
  const initialCmp = String(prefs.compare) === MEAN || (bySystem(String(prefs.compare)) && String(prefs.compare) !== initial) ? String(prefs.compare) : MEAN;
  selectEl = h("select", { id: "system-select" }, ...systems.map((s) => h("option", { value: s.name }, s.name)));
  compareEl = h("select", { id: "compare-select" }, h("option", { value: MEAN }, data.application.mean.label), ...systems.map((s) => h("option", { value: s.name }, s.name)));
  selectEl.value = initial;
  compareEl.value = initialCmp;

  const selCard = h("section", { class: "case case-selected", "aria-labelledby": "sel-name" });
  const cmpCard = h("section", { class: "case case-compared", "aria-labelledby": "cmp-name" });
  const strip = h("div", { class: "strip-track", "aria-hidden": "true" });
  const stripNote = h("p", { class: "strip-note" });
  const live = h("p", { id: "explorer-status", class: "showing", role: "status", "aria-live": "polite" });
  const exportBtn = h("button", { id: "export", type: "button", class: "primary" }, "Download this comparison (JSON)");
  const exportStatus = h("p", { id: "export-status", class: "export-status", role: "status", "aria-live": "polite" });
  const { min, max } = data.application.gap_range;
  const lo = Number(min), hi = Number(max);
  const markLeft = (gap: string) => `${(((Number(gap) - lo) / (hi - lo)) * 100).toFixed(2)}%`;
  const marks = systems.map((s) => { const m = h("span", { class: "mark", style: `left:${markLeft(s.values.gap)}`, "data-system": s.name }); strip.append(m); return m; });
  strip.append(h("span", { class: "mean-tick", style: `left:${markLeft(data.application.mean.values.gap)}` }));

  const card = (el: HTMLElement, headId: string, title: string, sub: string, v: Values, scale: number, body: HTMLElement[]) => {
    el.replaceChildren(
      h("h3", { id: headId }, h("span", { class: "sysname" }, title), " at 50 labels"),
      h("p", { class: "family" }, sub),
      gauge(v, scale, `${title} at 50 labels: stated width against real spread for PPI++ and the stratified interval`),
      ...body);
  };

  renderExplorer = () => {
    const sel = bySystem(selectEl.value)!;
    if (compareEl.value === sel.name) compareEl.value = MEAN;
    for (const opt of Array.from(compareEl.options)) opt.disabled = opt.value === sel.name;
    const cmp = compareEl.value === MEAN ? null : bySystem(compareEl.value)!;
    const meanV = data.application.mean.values;
    const cmpV = cmp ? cmp.values : meanV;
    const scale = scaleFor(sel.values, cmpV);
    card(selCard, "sel-name", sel.name, `Family: ${sel.family}`, sel.values, scale,
      [claim(sel.claim_id), valueTable(sel.values, `${sel.name} at 50 labels`, sel.claim_id)]);
    if (cmp) {
      card(cmpCard, "cmp-name", cmp.name, `Family: ${cmp.family}`, cmp.values, scale,
        [claim(cmp.claim_id), valueTable(cmp.values, `${cmp.name} at 50 labels`, cmp.claim_id)]);
    } else {
      card(cmpCard, "cmp-name", data.application.mean.label, "All 18 systems, each weighted equally", meanV, scale,
        [h("p", { class: "claim-meta" }, `Values from ${data.application.mean.claim_ids.join(", ")}; open “Exact endpoint, uncertainty and control” above for the full statements.`),
          valueTable(meanV, `${data.application.mean.label} at 50 labels`, data.application.mean.claim_ids.join(", "), `Table in the explorer: ${data.application.mean.label} at 50 labels`)]);
    }
    marks.forEach((m) => {
      m.classList.toggle("is-selected", m.dataset.system === sel.name);
      m.classList.toggle("is-compared", !!cmp && m.dataset.system === cmp.name);
    });
    stripNote.textContent = `Filled mark: ${sel.name}, gap ${sel.values.gap} (${sel.claim_id}). ${cmp ? `Open mark: ${cmp.name}, gap ${cmp.values.gap} (${cmp.claim_id}).` : `Tick: the mean, ${meanV.gap} (C5).`}`;
    live.textContent = `Showing ${sel.name} against ${cmp ? cmp.name : data.application.mean.label.toLowerCase()}`;
    exportStatus.textContent = "";
    writePrefs(PREFS_KEY, { system: sel.name, compare: compareEl.value });
  };
  selectEl.addEventListener("change", renderExplorer);
  compareEl.addEventListener("change", renderExplorer);

  exportBtn.addEventListener("click", () => {
    const sel = bySystem(selectEl.value)!;
    const cmp = compareEl.value === MEAN ? null : bySystem(compareEl.value)!;
    const compared = cmp
      ? { system: cmp.name, family: cmp.family, claim_id: cmp.claim_id, values: cmp.values }
      : { system: MEAN, label: data.application.mean.label, claim_ids: data.application.mean.claim_ids, values: data.application.mean.values };
    const ids = [sel.claim_id, ...(cmp ? [cmp.claim_id] : data.application.mean.claim_ids)];
    const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
    const file = `stratppi-comparison-${slug(sel.name)}-vs-${slug(cmp ? cmp.name : MEAN)}.json`;
    downloadJson(file, { kind: "stratppi-system-comparison", n_labels: data.application.n,
      selected: { system: sel.name, family: sel.family, claim_id: sel.claim_id, values: sel.values }, compared_with: compared }, data, ids);
    exportStatus.textContent = `Downloaded ${file}. To check it against the results, run python3 tools/check_export.py ${file} from the package root.`;
  });

  explorerEl = disclosure("explorer", "Explore one system at 50 labels",
    h("p", { class: "intro" }, h("strong", {}, "What the application does: "), "pick one of the 18 cohort systems to see its two intervals against their real spread, compare it with another system or with the mean, and download the values with their claim ids and the data hash. The two drawings share one scale."),
    h("div", { class: "controls" },
      h("p", { class: "control" }, h("label", { for: "system-select" }, "System"), selectEl),
      h("p", { class: "control" }, h("label", { for: "compare-select" }, "Compare with"), compareEl)),
    live,
    h("div", { class: "compare-grid" }, selCard, cmpCard),
    h("figure", { class: "strip" },
      h("figcaption", {}, "Where each system's gap at 50 labels falls among the 18, from the smallest to the largest (C7)"),
      h("div", { class: "strip-scale" }, h("span", { class: "strip-end" }, min), strip, h("span", { class: "strip-end" }, max)),
      stripNote),
    h("div", { class: "export-row" }, exportBtn, exportStatus));
  renderExplorer();
  return explorerEl;
}

function render(d: StudyData): void {
  data = d;
  claims = new Map(d.claims.map((c) => [c.id, c]));
  const reproduction = disclosure("paper-repro", "The paper and our reproduction of its Figure 2",
    scope("What was replicated:", "the paper's Figure 2 widths on AttributedQA, by an independent reimplementation of StratPPI."),
    subsection("What the paper set out to do", claim("C41")),
    subsection("Its method in plain terms", claim("C42")),
    subsection("The paper's AttributedQA experiment", claim("C43")),
    subsection("Our reproduction: RTR-10 under the paper's own sampling design", claim("C34"), claim("C35"), claim("C36")));
  const extension = disclosure("extension", "The extension: is the narrower width precision?",
    scope("What was extended and measured:", "whether the narrower width is precision, on 18 more AttributedQA systems whose true rate is known under this design."),
    subsection("Design of the extension", claim("C9"), claim("C10")),
    subsection("The gap at each number of labels, 18 systems", claim("C11"), gapByN(), claim("C12")),
    subsection("The answer fixed before the run, at 50 labels", claim("C13")),
    subsection("At 500 labels, 18 systems", claim("C3")),
    subsection("The paper's own measure at 50 labels, under this study's design", claim("C18")),
    subsection("Remedies at 50 labels, 18 systems", claim("C14"), claim("C15"), claim("C16"), claim("C17")),
    subsection("Number of strata at 100 labels, 18 systems", claim("C19")),
    subsection("Heuristic allocation at 50 labels, 18 systems", claim("C20")),
    subsection("Secondary predictions, 18 systems", claim("C21")));
  const limits = disclosure("limits", "Methods and limits: coverage under this study's setup",
    subsection("How this setup differs from the paper's, and what that does at 50 labels", claim("C25"), claim("C26"), claim("C27"), claim("C28")),
    subsection("Coverage at 50 labels under this study's design, 18 systems", claim("C22"), claim("C23")),
    subsection("On RTR-10, the system in the paper's figure, at 50 labels", claim("C24")),
    subsection("At 500 labels under this study's design, 18 systems", claim("C29")),
    subsection("What these results cover", claim("C30"), claim("C31")),
    subsection("Not yet run", claim("C32"), claim("C33")));
  const evidence = disclosure("evidence", "Evidence: separate validation and clean rerun",
    subsection("Separate validation of the extension run", claim("C37"), claim("C38"), claim("C40")),
    subsection("Clean rerun on the same machine", claim("C39")));
  const sources = disclosure("sources", "Sources and licenses", sourcesList());
  app.replaceChildren(firstScreen(d),
    h("div", { class: "disclosures wrap" }, reproduction, extension, explorer(), limits, evidence, sources));
}

async function start(): Promise<void> {
  status.hidden = false;
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const d = await loadData();
    render(d);
    app.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "Saved results loaded";
    status.hidden = true;
  } catch {
    app.hidden = true;
    app.replaceChildren();
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
  }
}

document.querySelector("#retry")!.addEventListener("click", () => void start());
void start();
