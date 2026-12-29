import "@fontsource-variable/fraunces/soft.css";
import "@fontsource-variable/figtree/index.css";
// The kit stylesheets, unchanged, bundled and minified with the page CSS so the first paint waits on one file.
import "../public/assets/system.css";
import "../public/assets/layout/layout.css";
import "./base.css";
import "./site.css";
import { loadData } from "./data";
import { readPrefs, writePrefs } from "./prefs";
import { Playback, reducedMotion } from "./playback";
import { downloadJson } from "./export";
import type { Question, Study } from "./types";

const BENCH_KEY = "colbert-qa-bench";
const THEME_KEY = "colbert-qa-theme";
const EXAMPLE = "question 8665";
const MAX_PINS = 3;
const PAGE = 10;
const CLAIMS_EXPORTED = ["C2", "C3", "C4", "C22", "C23", "C24", "C26"];

type FilterId = "declined" | "answered" | "all8" | "wrong" | "low42" | "r17" | "r18" | "miss";
const FILTERS: { id: FilterId; label: string; test: (q: Question) => boolean }[] = [
  { id: "declined", label: "Declined at t = 0", test: (q) => q.cite.status !== "answered" },
  { id: "answered", label: "Answered at t = 0", test: (q) => q.cite.status === "answered" },
  { id: "all8", label: "Declined by all 8 seeds", test: (q) => q.a4_declined === 8 },
  { id: "wrong", label: "Phi-2 wrong", test: (q) => !q.phi2_correct },
  { id: "low42", label: "ColBERT lowest 42", test: (q) => q.colbert_low42 },
  { id: "r17", label: "Release 17", test: (q) => q.features.release === "17" },
  { id: "r18", label: "Release 18", test: (q) => q.features.release === "18" },
  { id: "miss", label: "Human label: retrieval missed", test: (q) => q.human_recall === 0 },
];

interface BenchPrefs { filters: FilterId[]; pins: string[]; open: string }

const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;

const qnum = (qid: string) => qid.replace("question ", "");
const el = <K extends keyof HTMLElementTagNameMap>(tag: K, attrs: Record<string, string> = {}, text?: string): HTMLElementTagNameMap[K] => {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text !== undefined) node.textContent = text;
  return node;
};
const statusText = (q: Question) => q.cite.status === "answered" ? "Answered, quote found" : q.cite.status === "abstained" ? "Declined: abstained" : q.cite.status === "unverified" ? "Declined: quote not found" : "Declined: reply not parsed";
const recallText = (v: number | null) => v === null ? "No human label" : v === 1 ? "Human label: answer text retrieved" : "Human label: answer text missed";

function scoreStrip(q: Question): SVGSVGElement {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  const s = q.colbert_scores, w = 320, h = 72, lo = Math.floor(Math.min(...s)) - 1, hi = Math.ceil(Math.max(...s)) + 1;
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", `ColBERT scores of the 13 chunks, from ${s[0]} down to ${s[s.length - 1]}${q.cite.chunk ? `; the agent cited chunk ${q.cite.chunk}` : ""}`);
  const step = (w - 16) / s.length;
  s.forEach((v, i) => {
    const c = document.createElementNS(ns, "circle");
    c.setAttribute("cx", String(8 + step * i + step / 2));
    c.setAttribute("cy", String(8 + (h - 24) * (1 - (v - lo) / (hi - lo))));
    c.setAttribute("r", i + 1 === q.cite.chunk ? "6" : "4");
    c.setAttribute("class", i + 1 === q.cite.chunk ? "dot dot--cited" : "dot");
    svg.appendChild(c);
  });
  const t = document.createElementNS(ns, "text");
  t.setAttribute("x", "8"); t.setAttribute("y", String(h - 2)); t.setAttribute("class", "axis");
  t.textContent = `Chunks 1 to 13 by rank; scores ${lo} to ${hi}`;
  svg.appendChild(t);
  return svg;
}

function renderBench(data: Study): void {
  const byId = new Map(data.questions.map((q) => [q.qid, q]));
  const saved = readPrefs<BenchPrefs>(BENCH_KEY, { filters: [], pins: [], open: EXAMPLE });
  const state: BenchPrefs = {
    filters: Array.isArray(saved.filters) ? saved.filters.filter((f) => FILTERS.some((x) => x.id === f)) : [],
    pins: Array.isArray(saved.pins) ? [...new Set(saved.pins.filter((p) => byId.has(p)))].slice(0, MAX_PINS) : [],
    open: typeof saved.open === "string" && byId.has(saved.open) ? saved.open : EXAMPLE,
  };
  let query = "";
  let page = 0;
  const save = () => writePrefs(BENCH_KEY, state);

  app.replaceChildren();
  const toolbar = el("div", { class: "bench__toolbar" });
  const chips = el("div", { class: "chips", role: "group", "aria-label": "Filter the questions" });
  const chipButtons = FILTERS.map((f) => {
    const n = data.questions.filter(f.test).length;
    const b = el("button", { type: "button", class: "chip", "data-filter": f.id, "aria-pressed": String(state.filters.includes(f.id)) });
    b.append(el("span", {}, f.label), el("span", { class: "chip__n" }, String(n)));
    b.addEventListener("click", () => {
      walk.pause();
      state.filters = state.filters.includes(f.id) ? state.filters.filter((x) => x !== f.id) : [...state.filters, f.id];
      b.setAttribute("aria-pressed", String(state.filters.includes(f.id)));
      page = 0; save(); drawList();
    });
    chips.append(b);
    return b;
  });
  const searchWrap = el("div", { class: "search" });
  const searchLabel = el("label", { for: "find" }, "Find by number or words");
  const search = el("input", { id: "find", type: "search", autocomplete: "off", spellcheck: "false" });
  search.addEventListener("input", () => { walk.pause(); query = search.value.trim().toLowerCase(); page = 0; drawList(); });
  searchWrap.append(searchLabel, search);
  toolbar.append(chips, searchWrap);

  const play = el("div", { class: "walk" });
  const playBtn = el("button", { type: "button", id: "play", class: "btn btn--secondary" }, "Walk the 15 declined errors");
  const playState = el("p", { id: "playstate", class: "t-small walk__state", "aria-live": "polite" }, "Not started");
  play.append(playBtn, playState);

  const cols = el("div", { class: "bench__cols" });
  const listCol = el("div", { class: "bench__list" });
  const count = el("p", { class: "t-label bench__count", id: "count", "aria-live": "polite" });
  const list = el("ul", { class: "qlist", id: "qlist", role: "list" });
  const listRegion = el("div", { class: "qlist__region" });
  const pager = el("div", { class: "pager" });
  const prev = el("button", { type: "button", class: "btn btn--secondary", id: "prev" }, "Show previous 10");
  const next = el("button", { type: "button", class: "btn btn--secondary", id: "next" }, "Show next 10");
  const where = el("p", { class: "t-small pager__where", id: "where" });
  prev.addEventListener("click", () => { walk.pause(); page = Math.max(0, page - 1); drawList(); });
  next.addEventListener("click", () => { walk.pause(); page += 1; drawList(); });
  pager.append(prev, next, where);
  const empty = el("div", { class: "empty", id: "empty", hidden: "" });
  const clear = el("button", { type: "button", class: "btn btn--secondary", id: "clear" }, "Clear filters");
  empty.append(el("p", {}, "No question matches these filters."), clear);
  clear.addEventListener("click", () => {
    walk.pause();
    state.filters = []; query = ""; search.value = ""; page = 0;
    chipButtons.forEach((b) => b.setAttribute("aria-pressed", "false"));
    save(); drawList();
  });
  listRegion.append(list, empty);
  listCol.append(count, listRegion, pager);

  const detail = el("article", { class: "bench__detail", id: "detail", "aria-live": "polite", "aria-labelledby": "detail-h" });
  const side = el("aside", { class: "bench__side", "aria-labelledby": "pins-h" });
  cols.append(listCol, detail, side);
  const prov = el("p", { class: "t-small muted bench__prov" });
  prov.textContent = `Data sha256 ${data.data_sha256.slice(0, 16)}, package ${data.package_version}, runs ${data.runs.cite}, ${data.runs.forced}, ${data.runs.nocontext} and 8 sealed seeds.`;
  app.append(toolbar, play, cols, prov);

  function visible(): Question[] {
    return data.questions.filter((q) => state.filters.every((f) => FILTERS.find((x) => x.id === f)!.test(q))
      && (!query || qnum(q.qid).includes(query) || q.question.toLowerCase().includes(query)));
  }

  function drawList(): void {
    const rows = visible();
    const pages = Math.max(1, Math.ceil(rows.length / PAGE));
    page = Math.min(page, pages - 1);
    const shown = rows.slice(page * PAGE, page * PAGE + PAGE);
    const selected = shown.some((q) => q.qid === state.open) ? state.open : shown[0]?.qid ?? "";
    const selectionChanged = selected !== state.open;
    state.open = selected;
    if (selectionChanged) save();
    count.textContent = `${rows.length} of ${data.questions.length} questions`;
    where.textContent = rows.length ? `Rows ${page * PAGE + 1} to ${page * PAGE + shown.length}` : "";
    prev.disabled = page === 0;
    next.disabled = page >= pages - 1;
    pager.hidden = rows.length <= PAGE;
    list.replaceChildren(...shown.map((q) => {
      const li = el("li");
      const b = el("button", { type: "button", class: "qrow", "data-qid": q.qid, "aria-current": String(q.qid === state.open) });
      b.append(el("span", { class: "qrow__n" }, qnum(q.qid)), el("span", { class: "qrow__text" }, q.question));
      const tags = el("span", { class: "qrow__tags" });
      if (q.cite.status !== "answered") tags.append(el("span", { class: "tag tag--declined" }, "Declined at t = 0"));
      if (!q.phi2_correct) tags.append(el("span", { class: "tag tag--wrong" }, "Phi-2 wrong"));
      b.append(tags);
      b.addEventListener("click", () => openQuestion(q.qid, false));
      li.append(b);
      return li;
    }));
    empty.hidden = rows.length > 0;
    if (selectionChanged) { drawDetail(); drawSide(); }
  }

  function optionTags(q: Question, n: number): string[] {
    const t: string[] = [];
    if (q.answer === n) t.push("Correct answer");
    if (q.cite.answer === n) t.push(q.cite.status === "answered" ? "Agent's answer" : "Agent's pick, withheld");
    if (q.forced.answer === n) t.push("Forced pick");
    if (q.nocontext.answer === n) t.push("Options-only pick");
    return t;
  }

  function drawDetail(): void {
    const q = byId.get(state.open);
    detail.replaceChildren();
    if (!q) {
      detail.append(el("h3", { id: "detail-h" }, "No question selected"), el("p", {}, "Clear the filters or change the search to choose a question."));
      return;
    }
    const head = el("div", { class: "detail__head" });
    head.append(el("h3", { id: "detail-h" }, `Question ${qnum(q.qid)}`));
    const pin = el("button", { type: "button", class: "btn btn--secondary", id: "pin", "aria-pressed": String(state.pins.includes(q.qid)) }, state.pins.includes(q.qid) ? "Unpin this question" : "Pin to compare");
    const full = !state.pins.includes(q.qid) && state.pins.length >= MAX_PINS;
    if (full) { pin.setAttribute("disabled", ""); pin.setAttribute("aria-describedby", "pin-why"); }
    pin.addEventListener("click", () => togglePin(q.qid));
    head.append(pin);
    detail.append(head);
    if (full) detail.append(el("p", { class: "t-small muted", id: "pin-why" }, "Up to three questions can be compared. Unpin one first."));
    detail.append(el("p", { class: "detail__q" }, q.question));
    const ol = el("ol", { class: "options" });
    for (const [n, text] of q.options) {
      const li = el("li", { class: q.answer === n ? "option option--correct" : "option" });
      li.append(el("span", { class: "option__n" }, String(n)), el("span", { class: "option__text" }, text));
      const tags = optionTags(q, n);
      if (tags.length) li.append(el("span", { class: "option__tags" }, tags.join(", ")));
      ol.append(li);
    }
    detail.append(ol);
    const dl = el("dl", { class: "evidence-rows" });
    const row = (k: string, v: string) => { const d = el("div"); d.append(el("dt", {}, k), el("dd", {}, v)); dl.append(d); };
    row("Agent, cite arm", statusText(q) + (q.cite.chunk ? `, cited chunk ${q.cite.chunk}` : "") + ", temperature 0");
    row("Agent, 8 sealed seeds", `Declined by ${q.a4_declined} of 8 at temperature 0.7`);
    row("Phi-2, released file", q.phi2_correct ? "Right" : "Wrong");
    row("Agent, forced to pick", q.forced.correct ? "Right" : "Wrong");
    row("Agent, options only", q.nocontext.correct ? "Right" : "Wrong");
    row("ColBERT top-1 score", `${q.colbert_top1.toFixed(2)}, rank ${q.colbert_rank_low} of ${data.questions.length} from the lowest${q.colbert_low42 ? " (flagged)" : ""}`);
    row("Recall", recallText(q.human_recall));
    row("Type", `${q.features.category}, release ${q.features.release === "other" ? "not tagged" : q.features.release}`);
    detail.append(dl);
    const fig = el("figure", { class: "detail__scores" });
    fig.append(scoreStrip(q));
    detail.append(fig);
    list.querySelectorAll<HTMLButtonElement>(".qrow").forEach((b) => b.setAttribute("aria-current", String(b.dataset.qid === q.qid)));
  }

  function drawSide(): void {
    side.replaceChildren();
    side.append(el("h3", { id: "pins-h" }, `Pinned for comparison, ${state.pins.length} of ${MAX_PINS}`));
    if (!state.pins.length) {
      side.append(el("p", { class: "t-small" }, "No question pinned yet. Open one and press Pin to compare."));
    } else {
      const region = el("div", { class: "scroll-region", role: "region", "aria-label": "Pinned questions", tabindex: "0" });
      const table = el("table", { class: "ledger ledger--pins" });
      const thead = el("thead"); const tr = el("tr");
      ["Question", "t = 0", "Seeds", "Phi-2", ""].forEach((h) => tr.append(el("th", { scope: "col" }, h)));
      thead.append(tr); table.append(thead);
      const tbody = el("tbody");
      for (const id of state.pins) {
        const q = byId.get(id)!; const r = el("tr");
        r.append(el("th", { scope: "row" }, qnum(id)), el("td", {}, q.cite.status === "answered" ? "Answered" : "Declined"),
          el("td", {}, `${q.a4_declined} of 8`), el("td", {}, q.phi2_correct ? "Right" : "Wrong"));
        const td = el("td"); const rm = el("button", { type: "button", class: "link-button", "aria-label": `Remove question ${qnum(id)}` }, "Remove");
        rm.addEventListener("click", () => togglePin(id)); td.append(rm); r.append(td); tbody.append(r);
      }
      table.append(tbody); region.append(table); side.append(region);
    }
    const exp = el("button", { type: "button", class: "btn btn--secondary", id: "export" }, "Export the case file");
    exp.disabled = !state.pins.length && !state.open;
    const note = el("p", { class: "t-small muted" }, state.pins.length ? "Exports the pinned questions." : state.open ? "Exports the open question." : "Choose a question to export.");
    const done = el("p", { class: "t-small", id: "export-status", role: "status" });
    exp.addEventListener("click", () => {
      const ids = state.pins.length ? state.pins : [state.open];
      downloadJson("colbert-qa-case-file.json", { kind: "case-file", filters: state.filters, questions: ids.map((i) => byId.get(i)) }, data, CLAIMS_EXPORTED);
      done.textContent = `Case file saved with ${ids.length} question${ids.length > 1 ? "s" : ""}. Check it with tools/check_export.py.`;
    });
    side.append(exp, note, done);
  }

  function togglePin(qid: string): void {
    walk.pause();
    if (state.pins.includes(qid)) state.pins = state.pins.filter((p) => p !== qid);
    else if (state.pins.length < MAX_PINS) state.pins = [...state.pins, qid];
    save(); drawDetail(); drawSide();
    document.querySelector<HTMLButtonElement>("#pin")?.focus();
  }

  function openQuestion(qid: string, scroll: boolean, fromWalk = false): void {
    if (!fromWalk) walk.pause();
    if (fromWalk) page = Math.max(0, Math.floor(visible().findIndex((q) => q.qid === qid) / PAGE));
    state.open = qid; save();
    if (fromWalk) drawList();
    drawDetail(); drawSide();
    if (scroll) document.querySelector("#bench")?.scrollIntoView({ behavior: reducedMotion.matches ? "auto" : "smooth", block: "start" });
  }

  const caught = data.questions.filter((q) => q.cite.status !== "answered" && !q.phi2_correct).map((q) => q.qid);
  let step = -1;
  let finished = false;
  let playing = false;
  const walk = new Playback(caught.length, 2500, (i) => {
    step = i;
    openQuestion(caught[i], false, true);
    playState.textContent = `Error ${i + 1} of ${caught.length}: question ${qnum(caught[i])}`;
  }, (s) => {
    playing = s === "playing";
    finished = s === "done";
    playBtn.textContent = s === "playing" ? "Pause the walk" : finished ? "Walk the 15 declined errors again" : "Resume the walk";
    if (s === "paused") playState.textContent = step >= 0 ? `Error ${step + 1} of ${caught.length}: paused` : "paused";
    if (finished) playState.textContent = `Done: ${caught.length} of ${caught.length} shown`;
  });
  playBtn.addEventListener("click", () => {
    if (playing) { walk.pause(); playing = false; return; }
    state.filters = ["declined", "wrong"]; query = ""; search.value = "";
    chipButtons.forEach((b) => b.setAttribute("aria-pressed", String(state.filters.includes(b.dataset.filter as FilterId))));
    if (finished) { walk.reset(); finished = false; }
    walk.play();
  });
  document.addEventListener("visibilitychange", () => { if (document.hidden) playing = false; });


  page = Math.max(0, Math.floor(visible().findIndex((q) => q.qid === state.open) / PAGE));
  drawList(); drawDetail(); drawSide();
}

function setupTheme(): void {
  const btn = document.querySelector<HTMLButtonElement>("#theme-toggle");
  if (!btn) return;
  const sys = window.matchMedia("(prefers-color-scheme: dark)");
  const current = () => document.documentElement.getAttribute("data-theme") ?? (sys.matches ? "dark" : "light");
  const sync = () => { const dark = current() === "dark"; btn.setAttribute("aria-pressed", String(dark)); btn.textContent = dark ? "Light theme" : "Dark theme"; };
  btn.addEventListener("click", () => {
    const next = current() === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    writePrefs(THEME_KEY, { theme: next });
    sync();
  });
  sys.addEventListener("change", sync);
  sync();
}

async function start(): Promise<void> {
  status.hidden = false;
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const data = (await loadData()) as Study;
    if (!Array.isArray(data.questions) || data.questions.length === 0) throw new Error("no questions in data.json");
    renderBench(data);
    app.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    status.hidden = true;
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
  }
}

document.querySelector("#retry")!.addEventListener("click", () => void start());
setupTheme();
// The bench data loads after the page itself, so the first screen never waits on it.
if (document.readyState === "complete") void start();
else window.addEventListener("load", () => void start(), { once: true });
