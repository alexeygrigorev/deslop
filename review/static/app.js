// Deslop review: one document at a time, versions side by side (posts) or as aligned paragraph rows
// (long texts). Comments anchor to character offsets in a version's text; the server stores them.
"use strict";

const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const grade = s => s == null ? "" : s >= 0.75 ? "bad" : s >= 0.18 ? "warn" : "ok";
const fmt = s => s == null ? "–" : Number(s).toFixed(2);

const S = {
  labels: {}, sets: [], set: null, rows: [], idx: 0, comments: [],
  ui: { hl: true, diff: false, cm: true, changed: false },
  draft: null,   // {mode: "new"|"edit", id?, target: {kind, version, paragraph, start, end, span}, label}
};

async function api(method, path, body) {
  const r = await fetch(path, { method, headers: body ? { "Content-Type": "application/json" } : {}, body: body ? JSON.stringify(body) : undefined });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.detail ? (typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail)) : r.statusText);
  return data;
}

/* ---------- highlights: top 20% of neighbour-smoothed word weights (same as the compare page) ---------- */
function hlRanges(text, words) {
  const w = (words || []).filter(([s], i, a) => i === 0 || s >= a[i - 1][1]);
  if (!w.length) return [];
  const sm = w.map((v, i) => 0.5 * v[2] + 0.25 * (i > 0 && v[0] - w[i - 1][1] <= 2 ? w[i - 1][2] : 0)
    + 0.25 * (i < w.length - 1 && w[i + 1][0] - v[1] <= 2 ? w[i + 1][2] : 0));
  const sorted = [...sm].sort((a, b) => b - a);
  const cut = sorted[Math.max(0, Math.floor(sorted.length * 0.2) - 1)] || 0;
  const max = Math.max(0.0001, sorted[0] || 0);
  const alpha = v => v < cut || v <= 0 ? 0 : Math.min(0.75, 0.18 + 0.57 * (v - cut) / Math.max(0.0001, max - cut));
  const out = [];
  w.forEach(([s, e], i) => {
    const a = alpha(sm[i]);
    if (!a) return;
    let end = e;
    if (i < w.length - 1 && alpha(sm[i + 1]) && /^[ \t]{1,2}$/.test(text.slice(e, w[i + 1][0]))) end = w[i + 1][0];
    out.push({ s, e: end, a });
  });
  return out;
}

// span-level highlights (unslop check flags): every range shows, opacity scaled by its score gain
function spanRanges(words) {
  const w = (words || []).filter(([s, e, g]) => e > s && g > 0);
  const max = Math.max(0.0001, ...w.map(v => v[2]));
  return w.map(([s, e, g]) => ({ s, e, a: Math.min(0.75, 0.35 + 0.4 * g / max) }));  // every flag clearly visible
}

/* ---------- word diff (LCS over word and space tokens) ---------- */
function tokens(t) {
  const out = []; const re = /\s+|\S+\s*/g; let m;  // words carry their trailing space
  while ((m = re.exec(t))) out.push({ t: m[0], s: m.index, e: m.index + m[0].length });
  return out;
}
function addRun(list, s, e) {  // merge touching ranges into one run
  const last = list[list.length - 1];
  if (last && last[1] === s) last[1] = e; else list.push([s, e]);
}
function wordDiff(a, b, aBase = 0, bBase = 0) {
  const A = tokens(a), B = tokens(b), n = A.length, m = B.length;
  const res = { gone: [], ins: [], dels: [] };
  if (a === b) return res;
  if (n * m > 4e6) { res.gone.push([aBase, aBase + a.length]); res.ins.push([bBase, bBase + b.length]); return res; }
  const L = Array.from({ length: n + 1 }, () => new Uint32Array(m + 1));
  for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--)
    L[i][j] = A[i].t === B[j].t ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
  let i = 0, j = 0, delBuf = "", delAt = null;
  const flush = () => { if (delBuf.trim()) res.dels.push({ at: bBase + delAt, t: delBuf }); delBuf = ""; delAt = null; };
  while (i < n || j < m) {
    if (i < n && j < m && A[i].t === B[j].t) { flush(); i++; j++; }
    else if (i < n && (j >= m || L[i + 1][j] >= L[i][j + 1])) {  // deletions first, so old text reads before new
      if (delAt == null) delAt = j < m ? B[j].s : b.length;
      delBuf += A[i].t; addRun(res.gone, aBase + A[i].s, aBase + A[i].e); i++;
    } else { flush(); addRun(res.ins, bBase + B[j].s, bBase + B[j].e); j++; }
  }
  flush();
  return res;
}

/* ---------- render a slice of a version's text with all layers ---------- */
function renderSlice(text, lo, hi, L) {
  const pts = new Set([lo, hi]);
  const inR = ([s, e]) => e > lo && s < hi;
  const hl = L.hl.filter(r => inR([r.s, r.e])), cms = L.cm.filter(c => inR([c.start, c.end]));
  const ins = L.ins.filter(inR), gone = L.gone.filter(inR), dels = L.dels.filter(d => d.at >= lo && d.at <= hi);
  const pend = L.pending && inR(L.pending) ? [L.pending] : [];
  for (const r of hl) { pts.add(Math.max(lo, r.s)); pts.add(Math.min(hi, r.e)); }
  for (const c of cms) { pts.add(Math.max(lo, c.start)); pts.add(Math.min(hi, c.end)); }
  for (const [s, e] of [...ins, ...gone, ...pend]) { pts.add(Math.max(lo, s)); pts.add(Math.min(hi, e)); }
  for (const d of dels) pts.add(d.at);
  const P = [...pts].sort((a, b) => a - b);
  let out = "";
  for (let k = 0; k < P.length; k++) {
    const p = P[k];
    for (const d of dels) if (d.at === p) out += `<del data-t="${esc(d.t)}"></del>`;
    if (k === P.length - 1) break;
    const q = P[k + 1];
    if (q <= p) continue;
    const seg = esc(text.slice(p, q));
    const cls = [], style = [], attrs = [];
    const h = hl.find(r => r.s <= p && r.e >= q);
    if (h) { cls.push("hl"); style.push(`background: rgba(var(--marker), ${h.a.toFixed(2)})`); }
    const cc = cms.filter(c => c.start <= p && c.end >= q);
    if (cc.length) { cls.push("cm", "c-" + cc[cc.length - 1].label); attrs.push(`data-cids="${cc.map(c => c.id).join(" ")}"`); }
    if (ins.some(([s, e]) => s <= p && e >= q)) cls.push("ins");
    if (gone.some(([s, e]) => s <= p && e >= q)) cls.push("gone");
    if (pend.some(([s, e]) => s <= p && e >= q)) cls.push("pending");
    out += cls.length ? `<span class="${cls.join(" ")}"${style.length ? ` style="${style.join(";")}"` : ""} ${attrs.join(" ")}>${seg}</span>` : seg;
  }
  return out;
}

function layers(doc) {
  // per version: highlight ranges, span-like comments, diff marks, pending selection
  const vs = doc.versions, out = {};
  for (const v of vs) out[v.name] = { hl: S.ui.hl ? (v.hl === "tokens" ? hlRanges(v.text, v.words) : spanRanges(v.words)) : [], cm: [], ins: [], gone: [], dels: [], pending: null };
  if (S.ui.cm) for (const c of docComments()) if (c.start != null && out[c.version] && c.target === "span") out[c.version].cm.push(c);
  if (S.ui.diff && vs.length >= 2) {
    const [a, b] = vs;
    const parts = doc.paragraphs
      ? doc.paragraphs.filter(p => p.changed).map(p => wordDiff(p.before, p.after, p.before_start, p.after_start))
      : [wordDiff(a.text, b.text)];
    for (const d of parts) { out[a.name].gone.push(...d.gone); out[b.name].ins.push(...d.ins); out[b.name].dels.push(...d.dels); }
  }
  const t = S.draft && S.draft.mode === "new" && S.draft.target;
  if (t && t.kind === "span" && out[t.version]) out[t.version].pending = [t.start, t.end];
  return out;
}

/* ---------- views ---------- */
const doc = () => S.rows[S.idx];
const docComments = () => S.comments.filter(c => doc() && c.doc_id === doc().id);
const labName = l => S.labels[l] || l;
const labChip = c => `<span class="lab ${esc(c.label)}" data-cid="${esc(c.id)}">${esc(labName(c.label))}</span>`;

function verdictBar(vname) {
  const vc = docComments().filter(c => c.target === "version" && c.version === vname);
  return `<button class="link" data-act="verdict" data-v="${esc(vname)}">Verdict on ${esc(vname)}</button>
    ${vc.map(labChip).join(" ")}`;
}

function renderSetPicker() {
  $("w-changed").hidden = true;
  $("main").innerHTML = `<h1>Review sets</h1>
    <p class="hint">Each set holds documents with two or more versions. Pick one to start; comments are saved to <code>data_gold/comments.jsonl</code>.</p>
    <div class="sets">${S.sets.map(s => `<button class="setcard" data-set="${esc(s.name)}"><b>${esc(s.name)}</b><br>
      <span class="hint">${s.docs} ${s.kind === "long" ? "long texts" : "documents"} · ${esc(s.kind)} · ${s.comments} comments</span></button>`).join("") || "<p class='empty'>No sets in review/sets yet. Build one with review/build_set.py.</p>"}</div>
    <div class="keys">${KEYS_HELP}</div>`;
}

function renderPost(d, L) {
  const m = d.meta || {};
  const chips = [];
  if (m.changed != null) chips.push(m.changed ? `<span class="chip ok">rewrite accepted</span>` : `<span class="chip bad">kept original</span>`);
  if (m.rewrite_score != null && !m.changed) chips.push(`<span>best rewrite scored ${fmt(m.rewrite_score)}</span>`);
  for (const n of m.notes || []) chips.push(`<span class="chip">${esc(n)}</span>`);
  if ((m.missing || []).length) chips.push(`<span class="chip warn">missing: ${esc(m.missing.join(", "))}</span>`);
  if ((m.invented || []).length) chips.push(`<span class="chip warn">invented: ${esc(m.invented.join(", "))}</span>`);
  const vs = d.versions;
  return `<h1>${esc(d.title || d.id)}</h1>
    <div class="meta">${chips.join("")}<span>${esc(d.source || "")}</span></div>
    <div class="cols" style="grid-template-columns: repeat(${vs.length}, minmax(0, 1fr))">
    ${vs.map(v => `<div class="col">
      <div class="colhead"><span class="name">${esc(v.name)}</span><span class="score g-${grade(v.score)}">${fmt(v.score)}</span><span class="grow"></span></div>
      <div class="verdicts">${verdictBar(v.name)}</div>
      <div class="text" data-v="${esc(v.name)}" data-base="0">${renderSlice(v.text, 0, v.text.length, L[v.name])}</div>
    </div>`).join("")}</div>${fixList(d.meta)}`;
}

// fixes replace whole sentences: show the original sentence with the highlighted phrase marked
function oldSentence(f) {
  const s = f.sentence || "", t = f.text || "", i = t ? s.indexOf(t) : -1;
  if (!s || i < 0) return esc(t || s);
  return esc(s.slice(0, i)) + "<mark>" + esc(t) + "</mark>" + esc(s.slice(i + t.length));
}

// fixable.py sets: each highlighted span with the fix it proposes and the measured score gain
function fixList(m) {
  const fx = (m && m.fixes) || [];
  if (!fx.length) return "";
  return `<div class="fixes"><h2>Proposed fixes (${fx.length})</h2><ol>${fx.map(f =>
    `<li><span class="old">${oldSentence(f)}</span> → <span class="new">${esc(f.fix || "(delete)")}</span>
     <span class="chip">${esc(f.granularity || "")}</span><span class="chip">-${fmt(f.gain)}</span>${f.applied ? "" : `<span class="chip">not applied</span>`}</li>`
  ).join("")}</ol></div>`;
}

function renderLong(d, L) {
  const [a, b] = d.versions, m = d.meta || {};
  $("w-changed").hidden = false;
  const pc = docComments().filter(c => c.target === "paragraph");
  const rows = d.paragraphs.filter(p => !S.ui.changed || p.changed).map(p => {
    const side = (v, startKey) => {
      const txt = p[v.name], base = p[startKey];
      const mine = pc.filter(c => c.paragraph === p.i && c.version === v.name);
      return `<div class="${esc(v.name)}"><div class="text" data-v="${esc(v.name)}" data-base="${base}">${renderSlice(v.text, base, base + txt.length, L[v.name]) || "&nbsp;"}</div>
        <div class="pinfo"><button class="link" data-act="para" data-v="${esc(v.name)}" data-p="${p.i}">Comment on paragraph</button>${mine.map(labChip).join(" ")}
        <span class="grow"></span>${v.name === b.name ? scoreNote(p) : ""}</div></div>`;
    };
    return `<div class="prow ${p.changed ? "changed" : "unchanged"}" id="p-${p.i}">
      <div class="pnum">${p.i + 1}<span class="dot" title="${p.changed ? "rewritten" : "unchanged"}"></span></div>
      ${side(a, "before_start")}${side(b, "after_start")}</div>`;
  }).join("");
  return `<h1>${esc(d.title || d.id)}</h1>
    <div class="meta">
      <span>document</span><span class="score g-${grade(a.score)}">${fmt(a.score)}</span><span>→</span><span class="score g-${grade(b.score)}">${fmt(b.score)}</span>
      <span class="chip">${m.rewritten ?? d.paragraphs.filter(p => p.changed).length}/${d.paragraphs.length} paragraphs rewritten</span>
      ${m.words ? `<span class="chip">${m.words} words</span>` : ""}
      ${m.final_facts != null ? `<span class="chip">facts kept ${fmt(m.final_facts)}</span>` : ""}
      <span>${esc(d.source || "")}</span>
    </div>
    <div class="ptable">
      <div class="ph n">#</div>
      <div class="ph">${esc(a.name)} <span class="grow"></span>${verdictBar(a.name)}</div>
      <div class="ph">${esc(b.name)} <span class="grow"></span>${verdictBar(b.name)}</div>
      ${rows || `<p class="empty">No changed paragraphs.</p>`}
    </div>`;
}

function scoreNote(p) {
  if (p.before_score != null && p.after_score != null) {
    const dlt = p.after_score - p.before_score;
    return `<span title="Whole-document score before and after this paragraph's rewrite">doc ${fmt(p.before_score)} → ${fmt(p.after_score)} (${dlt <= 0 ? "" : "+"}${dlt.toFixed(2)})</span>`;
  }
  if (p.tried) return `<span>kept: ${esc(p.reason || "")}</span>`;
  return `<span>not rewritten</span>`;
}

function render() {
  const main = $("main");
  main.classList.toggle("hide-hl", !S.ui.hl);
  main.classList.toggle("hide-cm", !S.ui.cm);
  renderNav();
  if (!S.set) { renderSetPicker(); renderList(); return; }
  const d = doc();
  if (!d) { main.innerHTML = `<p class="empty">This set is empty.</p>`; renderList(); return; }
  const L = layers(d);
  $("w-changed").hidden = true;
  main.innerHTML = d.paragraphs ? renderLong(d, L) : renderPost(d, L);
  renderList();
}

function renderNav() {
  $("set").innerHTML = `<option value="">— choose a set —</option>` + S.sets.map(s => `<option value="${esc(s.name)}" ${s.name === S.set ? "selected" : ""}>${esc(s.name)} (${s.docs})</option>`).join("");
  const counts = {};
  for (const c of S.comments) counts[c.doc_id] = (counts[c.doc_id] || 0) + 1;
  $("doc").innerHTML = S.rows.map((r, i) => `<option value="${i}" ${i === S.idx ? "selected" : ""}>${i + 1}. ${esc((r.title || r.id).slice(0, 90))}${counts[r.id] ? ` · ${counts[r.id]}` : ""}</option>`).join("");
  $("doc").disabled = $("prev").disabled = $("next").disabled = !S.set;
}

function whereText(c) {
  const p = c.paragraph != null ? `¶${c.paragraph + 1} ` : "";
  if (c.target === "version") return `verdict · ${c.version}`;
  if (c.target === "paragraph") return `${p}${c.version} · paragraph`;
  return `${p}${c.version} · ${c.start}–${c.end}`;
}

function renderList() {
  const items = S.set ? docComments() : [];
  const order = v => (doc()?.versions || []).findIndex(x => x.name === v);
  items.sort((x, y) => order(x.version) - order(y.version) || (x.start ?? -1) - (y.start ?? -1));
  $("l-count").textContent = S.set ? `${items.length} here · ${S.comments.length} in set` : "";
  $("l-items").innerHTML = items.map(c => `<div class="item" id="it-${esc(c.id)}">
    <div class="top">${labChip(c)}<span class="where" data-goto="${esc(c.id)}">${esc(whereText(c))}</span><span class="grow"></span>
      <button class="link" data-edit="${esc(c.id)}">edit</button> <button class="link" data-del="${esc(c.id)}">delete</button></div>
    ${c.span && c.target !== "version" ? `<div class="span">${esc(c.span.length > 400 ? c.span.slice(0, 400) + "…" : c.span)}</div>` : ""}
    ${c.note ? `<div class="note">${esc(c.note)}</div>` : ""}
    ${c.fix ? `<div class="fix"><b>fix →</b> ${esc(c.fix)}</div>` : ""}
  </div>`).join("") || `<p class="empty">${S.set ? "No comments on this document yet." : ""}</p>`;
}

/* ---------- composer ---------- */
const LABEL_KEYS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "-"];

function renderComposer() {
  const D = S.draft, box = $("composer");
  box.classList.toggle("active", !!D);
  $("c-title").textContent = D?.mode === "edit" ? "Edit comment" : "New comment";
  $("c-labels").innerHTML = Object.entries(S.labels).map(([k, v], i) =>
    `<button data-label="${k}" class="${D?.label === k ? "on" : ""}">${esc(v)}<kbd>${LABEL_KEYS[i] || ""}</kbd></button>`).join("");
  if (!D) {
    $("c-target").innerHTML = "Select text in either version to comment on a span, or use “Comment on paragraph” / “Verdict”.";
    $("c-copy").hidden = true;
    return;
  }
  const t = D.target;
  const what = t.kind === "version" ? `Verdict on the whole <b>${esc(t.version)}</b> version`
    : t.kind === "paragraph" ? `Paragraph ${t.paragraph + 1} of <b>${esc(t.version)}</b>`
    : `Span in <b>${esc(t.version)}</b> (${t.start}–${t.end})`;
  $("c-target").innerHTML = what + (t.span && t.kind !== "version" ? `<div class="quote">${esc(t.span)}</div>` : "");
  $("c-copy").hidden = !(t.span && t.kind !== "version");
}

function startDraft(target) {
  S.draft = { mode: "new", target, label: S.draft?.mode === "new" ? S.draft.label : null };
  $("c-note").value = ""; $("c-fix").value = ""; $("c-err").hidden = true;
  renderComposer(); render();
  $("c-note").focus({ preventScroll: true });
}

function cancelDraft() {
  S.draft = null; $("c-note").value = ""; $("c-fix").value = ""; $("c-err").hidden = true;
  renderComposer(); render();
}

async function saveDraft() {
  const D = S.draft;
  if (!D) return;
  if (!D.label) { showErr("Pick a label first."); return; }
  try {
    if (D.mode === "edit") {
      await api("PUT", `/api/comments/${D.id}`, { label: D.label, note: $("c-note").value, fix: $("c-fix").value });
    } else {
      const t = D.target;
      const body = { set: S.set, doc_id: doc().id, version: t.version, label: D.label, note: $("c-note").value, fix: $("c-fix").value };
      if (t.kind === "span") Object.assign(body, { start: t.start, end: t.end });
      if (t.kind === "paragraph") body.paragraph = t.paragraph;
      await api("POST", "/api/comments", body);
    }
    S.draft = null; $("c-note").value = ""; $("c-fix").value = "";
    await loadComments(); renderComposer(); render(); refreshSets();
  } catch (e) { showErr(e.message); }
}

function showErr(m) { $("c-err").textContent = m; $("c-err").hidden = false; }

function editComment(id) {
  const c = S.comments.find(x => x.id === id);
  if (!c) return;
  S.draft = { mode: "edit", id, label: c.label, target: { kind: c.target, version: c.version, paragraph: c.paragraph, start: c.start, end: c.end, span: c.span } };
  $("c-note").value = c.note || ""; $("c-fix").value = c.fix || ""; $("c-err").hidden = true;
  renderComposer(); render();
  $("c-note").focus();
}

async function deleteComment(id) {
  if (!confirm("Delete this comment?")) return;
  await api("DELETE", `/api/comments/${id}`);
  if (S.draft?.id === id) S.draft = null;
  await loadComments(); renderComposer(); render(); refreshSets();
}

function flashComment(id) {
  const it = document.getElementById("it-" + id);
  if (it) { it.classList.add("flash"); it.scrollIntoView({ block: "nearest" }); setTimeout(() => it.classList.remove("flash"), 1200); }
  const c = S.comments.find(x => x.id === id);
  if (!c) return;
  let el = [...document.querySelectorAll(".cm")].find(e => e.dataset.cids.split(" ").includes(id));
  if (!el && c.paragraph != null) el = document.getElementById("p-" + c.paragraph);
  if (el) { el.scrollIntoView({ block: "center", behavior: "smooth" }); el.classList.add("flash"); setTimeout(() => el.classList.remove("flash"), 1200); }
}

/* ---------- selection -> span offsets ---------- */
function offsetIn(container, node, off) {
  const r = document.createRange();
  r.setStart(container, 0);
  r.setEnd(node, off);
  return Number(container.dataset.base) + r.toString().length;
}

function onMouseUp(ev) {
  const sel = window.getSelection();
  if (!sel || sel.isCollapsed) {
    const cm = ev.target.closest && ev.target.closest(".cm");
    if (cm) flashComment(cm.dataset.cids.split(" ").pop());
    return;
  }
  const r = sel.getRangeAt(0);
  const ca = r.startContainer.parentElement?.closest(".text"), cb = r.endContainer.parentElement?.closest(".text");
  let c1 = ca || (r.startContainer.closest && r.startContainer.closest(".text")), c2 = cb || (r.endContainer.closest && r.endContainer.closest(".text"));
  // a selection that runs past the text (to the card edge or into padding) is clipped to the text it covers
  if (!c1 || !c2) {
    const hit = [...document.querySelectorAll("#main .text")].filter(t => r.intersectsNode(t));
    if (!hit.length) return;
    if (!c1) { c1 = hit[0]; }
    if (!c2) { c2 = hit[hit.length - 1]; }
  }
  if (c1.dataset.v !== c2.dataset.v) return;
  const v = c1.dataset.v, text = doc().versions.find(x => x.name === v).text;
  const startIn = c1.contains(r.startContainer), endIn = c2.contains(r.endContainer);
  let s = startIn ? offsetIn(c1, r.startContainer, r.startOffset) : Number(c1.dataset.base);
  let e = endIn ? offsetIn(c2, r.endContainer, r.endOffset) : Number(c2.dataset.base) + c2.textContent.length;
  if (e < s) [s, e] = [e, s];
  while (s < e && /\s/.test(text[s])) s++;
  while (e > s && /\s/.test(text[e - 1])) e--;
  if (e <= s) return;
  if (S.draft?.mode === "edit") S.draft = null;
  sel.removeAllRanges();
  startDraft({ kind: "span", version: v, start: s, end: e, span: text.slice(s, e) });
}

/* ---------- loading and navigation ---------- */
async function refreshSets() { S.sets = await api("GET", "/api/sets"); renderNav(); }
async function loadComments() { S.comments = S.set ? await api("GET", `/api/comments?set=${encodeURIComponent(S.set)}`) : []; }

async function openSet(name, docId) {
  S.set = name || null; S.idx = 0; S.draft = null;
  S.rows = S.set ? await api("GET", `/api/sets/${encodeURIComponent(S.set)}`) : [];
  if (docId) S.idx = Math.max(0, S.rows.findIndex(r => r.id === docId));
  await loadComments();
  renderComposer(); render(); writeHash();
}

function go(delta) {
  if (!S.rows.length) return;
  S.idx = Math.min(S.rows.length - 1, Math.max(0, S.idx + delta));
  if (S.draft?.mode === "new") S.draft = null;
  renderComposer(); render(); writeHash(); window.scrollTo(0, 0);
}

function writeHash() {
  const h = S.set ? `#/${encodeURIComponent(S.set)}/${encodeURIComponent(doc()?.id || "")}` : "#/";
  if (location.hash !== h) history.replaceState(null, "", h);
}

const KEYS_HELP = `Keys: <kbd>j</kbd>/<kbd>k</kbd> next/previous document · <kbd>h</kbd> highlights · <kbd>d</kbd> diff · <kbd>c</kbd> comment marks · <kbd>u</kbd> changed only ·
  select text to comment · <kbd>1</kbd>–<kbd>0</kbd>, <kbd>-</kbd> pick a label · <kbd>Ctrl</kbd>+<kbd>Enter</kbd> save · <kbd>Esc</kbd> cancel`;

function bind() {
  $("set").onchange = e => openSet(e.target.value);
  $("doc").onchange = e => { S.idx = Number(e.target.value); go(0); };
  $("prev").onclick = () => go(-1);
  $("next").onclick = () => go(1);
  for (const [id, key] of [["t-hl", "hl"], ["t-diff", "diff"], ["t-cm", "cm"], ["t-changed", "changed"]])
    $(id).onchange = e => { S.ui[key] = e.target.checked; render(); };
  $("c-save").onclick = saveDraft;
  $("c-cancel").onclick = cancelDraft;
  $("c-copy").onclick = () => { if (S.draft?.target?.span) { $("c-fix").value = S.draft.target.span; $("c-fix").focus(); } };
  $("c-labels").onclick = e => {
    const b = e.target.closest("button[data-label]");
    if (!b || !S.draft) return;
    S.draft.label = b.dataset.label; renderComposer();
  };
  $("main").addEventListener("mouseup", onMouseUp);
  document.body.addEventListener("click", e => {
    const t = e.target.closest("[data-act],[data-set],[data-edit],[data-del],[data-goto],.lab[data-cid]");
    if (!t) return;
    if (t.dataset.set) return openSet(t.dataset.set);
    if (t.dataset.edit) return editComment(t.dataset.edit);
    if (t.dataset.del) return deleteComment(t.dataset.del);
    if (t.dataset.goto) return flashComment(t.dataset.goto);
    if (t.dataset.cid) return flashComment(t.dataset.cid);
    if (t.dataset.act === "verdict") return startDraft({ kind: "version", version: t.dataset.v });
    if (t.dataset.act === "para") {
      const p = doc().paragraphs[Number(t.dataset.p)];
      return startDraft({ kind: "paragraph", version: t.dataset.v, paragraph: p.i, span: p[t.dataset.v] });
    }
  });
  document.addEventListener("keydown", e => {
    const typing = /^(TEXTAREA|INPUT|SELECT)$/.test(document.activeElement?.tagName);
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey) && S.draft) { e.preventDefault(); return saveDraft(); }
    if (e.key === "Escape" && S.draft) { e.preventDefault(); document.activeElement.blur(); return cancelDraft(); }
    if (typing || e.ctrlKey || e.metaKey || e.altKey) return;
    if (S.draft && LABEL_KEYS.includes(e.key)) {
      const k = Object.keys(S.labels)[LABEL_KEYS.indexOf(e.key)];
      if (k) { S.draft.label = k; renderComposer(); }
      return;
    }
    const toggle = { h: "t-hl", d: "t-diff", c: "t-cm", u: "t-changed" }[e.key];
    if (toggle) { const cb = $(toggle); cb.checked = !cb.checked; cb.onchange({ target: cb }); return; }
    if (e.key === "j") go(1);
    if (e.key === "k") go(-1);
  });
}

(async function init() {
  bind();
  S.labels = await api("GET", "/api/labels");
  await refreshSets();
  const [, setName, docId] = decodeURIComponent(location.hash).split("/");
  if (setName && S.sets.some(s => s.name === setName)) await openSet(setName, docId);
  else { renderComposer(); render(); }
})();
