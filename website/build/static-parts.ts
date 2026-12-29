// Fills the markers in index.html from public/data.json at build time, so the field, the walk-through
// figures and the evidence list are in the page before any script runs.

export const EXAMPLE = "question 8665";

interface Row {
  qid: string;
  phi2_correct: boolean;
  colbert_scores: number[];
  colbert_low42: boolean;
  cite: { status: string; answer: number | null; chunk: number | null };
  forced: { answer: number | null; correct: boolean };
}

const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const num = (qid: string) => qid.replace("question ", "");

// Waffles are drawn as SVG from counts in the analysis files, one square per labelled question.
type Group = { n: number; cls: string[]; cols: number; head: string; label: string[]; foot?: string };

function squares(g: Group, x0: number, y0: number, t: number, gap: number): string {
  let out = "", k = 0;
  for (const [count, cls] of g.cls.map((c) => c.split(":")).map(([c, n]) => [Number(n), c] as [number, string])) {
    for (let i = 0; i < count; i++, k++) {
      const x = x0 + (k % g.cols) * (t + gap), y = y0 + Math.floor(k / g.cols) * (t + gap);
      out += `<rect class="sq ${cls}" x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${t.toFixed(1)}" height="${t.toFixed(1)}" rx="3"/>`;
    }
  }
  return out;
}

function headText(g: Group, x: number, y: number, big: number, small: number): string {
  return `<text class="w-n" x="${x}" y="${y + big}" style="font-size:${big}px">${g.head}</text>`
    + g.label.map((l, i) => `<text class="w-l" x="${x}" y="${y + big + 8 + (i + 1) * (small + 6)}" style="font-size:${small}px">${esc(l)}</text>`).join("");
}

function waffleRow(groups: Group[], t: number, gap: number, ggap: number, label: string, cls: string): string {
  const rows = Math.max(...groups.map((g) => Math.ceil(g.n / g.cols)));
  const headH = 40 + 8 + 2 * 22 + 16;
  let x = 0, body = "";
  for (const g of groups) {
    const w = g.cols * (t + gap) - gap;
    body += headText(g, x, 0, 40, 16) + squares(g, x, headH, t, gap);
    if (g.foot) body += `<text class="w-l" x="${x}" y="${headH + rows * (t + gap) + 20}" style="font-size:16px">${esc(g.foot)}</text>`;
    x += w + ggap;
  }
  const W = x - ggap, H = headH + rows * (t + gap) - gap + (groups.some((g) => g.foot) ? 32 : 0);
  return `<svg class="${cls}" viewBox="0 0 ${W.toFixed(0)} ${H.toFixed(0)}" role="img" aria-label="${esc(label)}">${body}</svg>`;
}

function waffleStack(groups: Group[], W: number, cols: number, label: string, cls: string): string {
  const gap = 3, t = (W - (cols - 1) * gap) / cols;
  let y = 0, body = "";
  for (const g of groups) {
    body += `<text class="w-n" x="0" y="${y + 24}" style="font-size:24px">${g.head}</text><text class="w-l" x="${g.head.length * 14 + 10}" y="${y + 22}" style="font-size:14px">${esc(g.label.join(" "))}</text>`;
    y += 36;
    body += squares({ ...g, cols }, 0, y, t, gap);
    y += Math.ceil(g.n / cols) * (t + gap) + 16;
  }
  return `<svg class="${cls}" viewBox="0 0 ${W} ${(y - 16).toFixed(0)}" role="img" aria-label="${esc(label)}">${body}</svg>`;
}

// Hero: Phi-2's 366 released outcomes, the 74 errors split by the error file's retrieval label (the paper's Table VIII).
function waffle366(a: any, phi2Right: number): string {
  const miss = a.errors_with_miss, hit = a.errors_labelled - a.errors_with_miss;
  const groups: Group[] = [
    { n: miss, cls: [`sq--wrong sq--miss:${miss}`], cols: 5, head: String(miss), label: ["no chunk"] },
    { n: hit, cls: [`sq--wrong:${hit}`], cols: 5, head: String(hit), label: ["retrieved"] },
    { n: phi2Right, cls: [`sq--right:${phi2Right}`], cols: 37, head: String(phi2Right), label: ["right"] },
  ];
  const label = `The ${miss + hit + phi2Right} questions as squares: ${miss} Phi-2 errors with no answer-bearing chunk in the top 13, ${hit} errors where the answer text was retrieved, and ${phi2Right} right answers.`;
  return waffleRow(groups, 21, 4, 44, label, "w-svg w-svg--wide") + waffleStack(groups, 342, 28, label, "w-svg w-svg--narrow");
}

// Errors: the 74 errors beside the 88 correct questions of the 122-question sample, misses first in each.
function attrWaffles(a: any): string {
  const groups: Group[] = [
    { n: a.errors_labelled, cls: [`sq--wrong sq--miss:${a.errors_with_miss}`, `sq--wrong:${a.errors_labelled - a.errors_with_miss}`], cols: 10, head: String(a.errors_labelled), label: ["Phi-2 errors"], foot: `${a.errors_with_miss} retrieval misses` },
    { n: a.correct_labelled, cls: [`sq--right sq--miss:${a.correct_with_miss}`, `sq--right:${a.correct_labelled - a.correct_with_miss}`], cols: 10, head: String(a.correct_labelled), label: ["correct, sample"], foot: `${a.correct_with_miss} retrieval misses` },
  ];
  const label = `${a.errors_labelled} Phi-2 errors, ${a.errors_with_miss} of them with a retrieval miss, beside ${a.correct_labelled} correct questions of the human-labelled sample, ${a.correct_with_miss} of them with a miss`;
  return waffleRow(groups, 20, 4, 56, label, "w-svg c-wide") + waffleRow(groups, 12, 3, 48, label, "w-svg c-narrow");
}

function attrRail(a: any): string {
  return attrRailAt(a, 560, "c-wide") + attrRailAt(a, 342, "c-narrow");
}

function attrRailAt(a: any, w: number, cls: string): string {
  const left = 16, right = w - 16, x = (v: number) => left + (right - left) * v;
  const f = (v: number) => v.toFixed(2);
  const rows: [string, number, number[], string][] = [["Error-file labels", a.af, a.af_ci95, "pt--agent"], ["Sample labels only", a.sample_only_af, a.sample_only_af_ci95, "pt--colbert"]];
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((t) => `<line class="${t === 0.5 ? "grid grid--ref" : "grid"}" x1="${x(t)}" x2="${x(t)}" y1="80" y2="210"/><text class="axis" x="${x(t)}" y="232" text-anchor="middle">${t}</text>`).join("");
  return `<svg class="${cls}" viewBox="0 0 ${w} 246" role="img" aria-label="Share of Phi-2's errors a retrieval miss accounts for: ${f(a.af)}, 95% interval ${f(a.af_ci95[0])} to ${f(a.af_ci95[1])} with the error file's labels; ${f(a.sample_only_af)}, ${f(a.sample_only_af_ci95[0])} to ${f(a.sample_only_af_ci95[1])} with the sample's own labels; the dashed line is the paper's half">`
    + `<text class="axis" x="${left}" y="16">${w < 400 ? "Estimated share (dashed: half)" : "Estimated share (dashed: paper’s half)"}</text>${ticks}`
    + rows.map(([name, v, [lo, hi], cls], i) => { const y = 94 + i * 80;
      return `<rect class="rail-label-bg" x="${left - 4}" y="${y - 62}" width="${w - 24}" height="50"/><text class="lab" x="${left}" y="${y - 40}">${name}</text><text class="lab" x="${left}" y="${y - 18}">${f(v)} (${f(lo)} to ${f(hi)})</text><line class="ci" x1="${x(lo)}" x2="${x(hi)}" y1="${y}" y2="${y}"/><circle class="pt ${cls}" cx="${x(v)}" cy="${y}" r="7"><title>${name}: ${f(v)}, 95% interval ${f(lo)} to ${f(hi)}</title></circle>`; }).join("")
    + `</svg>`;
}

// Result: the 11 cite-arm decodes, agent risk ratio with its interval and the ColBERT flag at the same coverage.
function forestAt(decodes: any[], a4: any, w: number, cls: string): string {
  const left = w < 400 ? 64 : 92, right = w - 20, top = 40, rowH = w < 400 ? 34 : 30;
  const lo = 0.4, hi = 4;
  const x = (v: number) => left + (right - left) * (Math.log(v) - Math.log(lo)) / (Math.log(hi) - Math.log(lo));
  const f = (v: number) => v.toFixed(2);
  const n = decodes.length, pooledY = top + n * rowH + 24, h = pooledY + 56;
  const ticks = [0.5, 1, 2, 4].map((t) => `<line class="${t === 1 ? "grid grid--ref" : "grid"}" x1="${x(t)}" x2="${x(t)}" y1="${top - 12}" y2="${pooledY + 16}"/><text class="axis" x="${x(t)}" y="${pooledY + 36}" text-anchor="middle">${t}</text>`).join("");
  const sealed = decodes.findIndex((d) => d.sealed_in === "AMENDMENT-4.md");
  const band = `<rect class="band" x="0" y="${top + sealed * rowH - rowH / 2}" width="${w}" height="${(n - sealed) * rowH}" rx="6"/>`;
  const rows = decodes.map((d, i) => { const y = top + i * rowH; const [l, u] = d.rr_agent_ci95;
    return `<text class="axis" x="8" y="${y + 4}">${d.label}</text><line class="ci ci--thin" x1="${x(l)}" x2="${x(u)}" y1="${y}" y2="${y}"/>`
      + `<rect class="pt pt--colbert" x="${x(d.rr_colbert) - 5}" y="${y - 5}" width="10" height="10" rx="2"><title>${d.label}: ColBERT lowest ${d.declined} flag, risk ratio ${f(d.rr_colbert)}</title></rect>`
      + `<circle class="pt ${d.meets_target ? "pt--agent" : "pt--open"}" cx="${x(d.rr_agent)}" cy="${y}" r="6"><title>${d.label}: agent declined ${d.declined}, risk ratio ${f(d.rr_agent)} (${f(l)} to ${f(u)})${d.meets_target ? ", meets the sealed target" : ""}</title></circle>`; }).join("");
  const g = a4.geometric_mean_rr_agent, [gl, gu] = a4.geometric_mean_rr_agent_ci95;
  const pooled = `<text class="axis" x="8" y="${pooledY + 4}">8 seeds</text><line class="ci" x1="${x(gl)}" x2="${x(gu)}" y1="${pooledY}" y2="${pooledY}"/><path class="pt pt--agent" d="M${x(g)} ${pooledY - 8}l8 8-8 8-8-8z"><title>8 sealed seeds, geometric-mean risk ratio ${f(g)} (${f(gl)} to ${f(gu)})</title></path>`;
  return `<svg class="${cls}" viewBox="0 0 ${w} ${h}" role="img" aria-label="Risk ratio of Phi-2 error, declined against answered, for 11 cite-arm decodes on a log scale. Temperature 0: ${f(decodes[0].rr_agent)}. Seeds 1 to 10 at temperature 0.7 range from ${f(Math.min(...decodes.slice(1).map((d) => d.rr_agent)))} to ${f(Math.max(...decodes.slice(1).map((d) => d.rr_agent)))}. 8 sealed seeds pooled: ${f(g)}, 95% interval ${f(gl)} to ${f(gu)}. Squares mark the ColBERT lowest-score flag at the same number of questions.">`
    + band + `<text class="axis" x="${w < 400 ? 8 : left}" y="16">${w < 400 ? "Risk ratio (1 = no difference), log scale" : "Risk ratio, log scale (1 = no difference)"}</text>` + ticks + rows + pooled + `</svg>`;
}

function forest(decodes: any[], a4: any): string {
  return forestAt(decodes, a4, 640, "c-wide") + forestAt(decodes, a4, 342, "c-narrow");
}

function scores(r: Row): string {
  const s = r.colbert_scores;
  const lo = 20, hi = 23, w = 440, h = 236, left = 44, bottom = 36, top = 36;
  const bw = (w - left - 8) / s.length;
  const y = (v: number) => top + (h - top - bottom) * (1 - (v - lo) / (hi - lo));
  const bars = s.map((v, i) => `<circle class="${i + 1 === r.cite.chunk ? "dot dot--cited" : "dot"}" cx="${(left + i * bw + bw / 2).toFixed(1)}" cy="${y(v).toFixed(1)}" r="${i + 1 === r.cite.chunk ? 9 : 6}"/>`).join("");
  const ticks = [20, 21, 22, 23].map((t) => `<line class="grid" x1="${left}" x2="${w - 8}" y1="${y(t)}" y2="${y(t)}"/><text class="axis" x="${left - 8}" y="${y(t) + 4}" text-anchor="end">${t}</text>`).join("");
  const labels = s.map((_, i) => `<text class="axis" x="${(left + i * bw + bw / 2).toFixed(1)}" y="${h - bottom + 18}" text-anchor="middle">${i + 1}</text>`).join("");
  return `<svg viewBox="0 -10 ${w} ${h + 34}" role="img" aria-label="ColBERT scores of the 13 chunks for question ${num(r.qid)}, from ${s[0]} for chunk 1 down to ${s[s.length - 1]} for chunk 13; the agent cited chunk ${r.cite.chunk}">${ticks}${bars}${labels}<text class="axis" x="${left}" y="${h + 8}">Chunk rank (highest score first)</text><text class="axis" x="4" y="14">ColBERT score</text></svg>`;
}

function reasons(abstained: number, unverified: number, answered: number): string {
  const n = abstained + unverified + answered, w = 440;
  const x1 = (answered / n) * w, x2 = ((answered + unverified) / n) * w;
  return `<svg viewBox="0 -10 ${w} 170" role="img" aria-label="${n} questions: ${answered} answered with a quote found in the chunks, ${unverified} declined because the quote was not found, ${abstained} declined by abstaining">`
    + `<rect class="seg seg--answered" x="0" y="24" width="${x1.toFixed(1)}" height="56" rx="4"/>`
    + `<rect class="seg seg--unverified" x="${(x1 + 2).toFixed(1)}" y="24" width="${(x2 - x1 - 2).toFixed(1)}" height="56" rx="4"/>`
    + `<rect class="seg seg--abstained" x="${(x2 + 2).toFixed(1)}" y="24" width="${(w - x2 - 2).toFixed(1)}" height="56" rx="4"/>`
    + `<text class="axis" x="0" y="16">Answered, quote found: ${answered}</text>`
    + `<text class="axis" x="${w}" y="104" text-anchor="end">Quote not found in the chunks: ${unverified}</text>`
    + `<text class="axis" x="${w}" y="124" text-anchor="end">Abstained, no answer: ${abstained}</text></svg>`;
}

function exampleRecord(r: Row): string {
  return `<dl class="record">`
    + `<div><dt>Question</dt><dd>${num(r.qid)}</dd></div>`
    + `<div><dt>Agent status</dt><dd>Declined: quote not found</dd></div>`
    + `<div><dt>Chunk it cited</dt><dd>${r.cite.chunk}</dd></div>`
    + `<div><dt>Option it chose</dt><dd>${r.cite.answer}</dd></div>`
    + `<div><dt>Phi-2, released file</dt><dd>Wrong</dd></div>`
    + `<div><dt>Retriever flag</dt><dd>${r.colbert_low42 ? "In the lowest 42" : "Not in the lowest 42"}</dd></div>`
    + `</dl>`;
}

function claimsList(data: { claims: { id: string; text: string }[]; claim_labels: Record<string, string> }): string {
  return `<ol class="evidence">${data.claims.map((c) => `<li><span class="evidence__id">${c.id}</span> <span class="evidence__label">${esc(data.claim_labels[c.id])}</span><span class="evidence__text">${esc(c.text)}</span></li>`).join("")}</ol>`;
}

function recount(b: any, falcon: number[]): string {
  return recountAt(b, falcon, 520, "c-wide") + recountAt(b, falcon, 342, "c-narrow");
}

function recountAt(b: any, falcon: number[], w: number, cls: string): string {
  // Reported values are the paper's own (Table I, Sec. IV-A3, Table IV), as claims C15, C16, C17 and C36 quote them.
  const rows: [string, number[], number][] = [
    ["ColBERT recall, top 13 (Table I)", b.R1_colbert_human_hits, 80.3],
    ["BM25 recall, top 13 (Table I)", b.R2_bm25_human_hits, 77.1],
    ["GPT-4o-mini judge, found", b.R3_judge_found_top13, 96.99],
    ["Phi-2 accuracy (Table IV)", b.R4_phi2_correct, 80.3],
    ["Falcon accuracy (Table IV)", falcon, 60.1],
  ];
  const left = 0, bw = w - 8, rowH = w < 400 ? 62 : 60;
  const body = rows.map(([name, [k, n], rep], i) => { const y = 24 + i * rowH, v = 100 * k / n;
    return `<text class="lab" x="${left}" y="${y}">${esc(w < 400 ? name.replace(/ \(.*\)$/, "") : name)}: ${k} of ${n} (${v.toFixed(1)}%)</text>`
      + `<rect class="seg seg--answered" x="${left}" y="${y + 12}" width="${bw}" height="${w < 400 ? 28 : 22}" rx="4"/>`
      + `<rect class="seg seg--recount" x="${left}" y="${y + 12}" width="${(bw * v / 100).toFixed(1)}" height="${w < 400 ? 28 : 22}" rx="4"><title>${esc(name)}: recounted ${v.toFixed(1)}%, reported ${rep}%</title></rect>`
      + `<line class="rep" x1="${(bw * rep / 100).toFixed(1)}" x2="${(bw * rep / 100).toFixed(1)}" y1="${y + 4}" y2="${y + (w < 400 ? 48 : 40)}"/>`; }).join("");
  return `<svg class="recount ${cls}" viewBox="0 0 ${w} ${24 + rows.length * rowH + 12}" role="img" aria-label="Recounted shares against the paper: ${rows.map(([n, [k, t], rep]) => `${n} ${k} of ${t}, reported ${rep}%`).join("; ")}. The upright line marks the reported value.">${body}</svg>`;
}

// Checks: every decision re-derived or rerun, one bar per run of 326 questions.
function agreeWall(): string {
  return agreeWallAt(620, "c-wide") + agreeWallAt(342, "c-narrow");
}

function agreeWallAt(w: number, cls: string): string {
  const groups: [string, string[], number][] = [
    [w < 400 ? "Amendment 3 rule, temperature 0" : "Re-derived with the Amendment 3 rule, temperature 0", ["Cite or decline", "Forced to pick", "Options only"], 0],
    [w < 400 ? "Re-derived again, temperature 0.7" : "Re-derived by the second implementation, temperature 0.7", ["Seed 1", "Seed 2", "Seed 3", "Seed 4", "Seed 5", "Seed 6", "Seed 7", "Seed 8", "Seed 9", "Seed 10"], 0],
    ["Rerun from a fresh environment", ["Cite, t = 0", "Forced", "Options only", "Seed 3"], 0],
  ];
  const left = 112, bh = w < 400 ? 16 : 12, step = w < 400 ? 24 : 18;
  let y = 0, body = "";
  for (const [title, rows] of groups) {
    y += 18; body += `<text class="lab" x="0" y="${y}">${esc(title)}</text>`; y += 10;
    for (const r of rows) { body += `<text class="axis" x="0" y="${y + 11}">${esc(r)}</text><rect class="seg seg--same" x="${left}" y="${y}" width="${w - left}" height="${bh}" rx="2"><title>${esc(r)}: 326 of 326 the same</title></rect>`; y += step; }
    y += 10;
  }
  return `<svg class="wall ${cls}" viewBox="0 0 ${w} ${y}" role="img" aria-label="Every bar is one run of 326 questions with every decision the same: 3 arms re-derived with the Amendment 3 parser rule, 10 seeds re-derived by the second implementation, and 4 reruns from a fresh environment">${body}</svg>`;
}

function labelsSvg(data: { claims: { id: string }[]; claim_labels: Record<string, string> }): string {
  const order = ["released-output replay", "actual local execution", "clean rerun", "separately implemented local validation", "authored diagnostic"];
  const by = new Map<string, string[]>();
  for (const c of data.claims) { const l = data.claim_labels[c.id]; by.set(l, [...(by.get(l) ?? []), c.id]); }
  const labels = [...order.filter((l) => by.has(l)), ...[...by.keys()].filter((l) => !order.includes(l))];
  const t = 22, gap = 4, cols = 14; let y = 0, body = "";
  labels.forEach((l, i) => { y += 18; body += `<text class="lab" x="0" y="${y}">${esc(l[0].toUpperCase() + l.slice(1))}</text>`; y += 10;
    by.get(l)!.forEach((id, k) => { body += `<rect class="sq sq--l${i}" x="${(k % cols) * (t + gap)}" y="${y + Math.floor(k / cols) * (t + gap)}" width="${t}" height="${t}" rx="3"><title>${id}</title></rect>`; });
    y += Math.ceil(by.get(l)!.length / cols) * (t + gap) + 8; });
  return `<svg class="labels-svg" viewBox="0 0 ${cols * (t + gap) - gap} ${y}" role="img" aria-label="The ${data.claims.length} claims grouped by evidence label: ${labels.map((l) => `${l} ${by.get(l)!.length}`).join(", ")}">${body}</svg>`;
}

// The Falcon file's count is recorded in claim C36 (from GAP.md); no results file holds it.
function falconCount(claims: { id: string; text: string }[]): number[] {
  const m = /gives (\d+) of (\d+)/.exec(claims.find((c) => c.id === "C36")?.text ?? "");
  if (!m) throw new Error("claim C36 lost the Falcon count");
  return [Number(m[1]), Number(m[2])];
}

export function renderStatic(html: string, data: any): string {
  const rows: Row[] = data.questions;
  const ex = rows.find((r) => r.qid === EXAMPLE);
  if (!ex) throw new Error(`${EXAMPLE} is not in data.json`);
  const p = data.primary;
  const [right, total] = data.baseline.R4_phi2_correct;
  if (total - right !== data.attribution.errors_labelled) throw new Error("the error count differs between rescore.json and the attribution");
  const parts: Record<string, string> = {
    waffle: waffle366(data.attribution, right),
    attr: attrWaffles(data.attribution),
    attrrail: attrRail(data.attribution),
    forest: forest(data.decodes, data.a4),
    scores: scores(ex),
    record: exampleRecord(ex),
    reasons: reasons(p.declined_by_status.abstained, p.declined_by_status.unverified, p.n - p.declined),
    claims: claimsList(data),
    labels: labelsSvg(data),
    wall: agreeWall(),
    recount: recount(data.baseline, falconCount(data.claims)),
  };
  return html.replace(/<!--@(\w+)-->/g, (m, key) => {
    if (!(key in parts)) throw new Error(`unknown marker ${m}`);
    return parts[key];
  });
}
