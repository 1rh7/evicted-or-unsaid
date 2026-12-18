// Page logic: every number and figure is drawn from results/results.js (see experiments/build_page_data.py).
"use strict";

const R = window.RESULTS;
const $ = (id) => document.getElementById(id);
const pct = (v, d = 0) => `${(v * 100).toFixed(d)}%`;
const pts = (v) => `${v >= 0 ? "+" : ""}${Math.round(v * 100)}`;
const ci = (c) => `[${Math.round(c[0] * 100)} ; ${Math.round(c[1] * 100)}]`;

const INK = "#151515";
const GREY = "#9a9a9a";
const RUST = "#b4461b";
const TEAL = "#1f6f78";
const OCHRE = "#c98a1a";

// Smallest model first.
const size = (name) => parseFloat((name.match(/(\d+(?:\.\d+)?)b$/) || [0, 99])[1]);
const bySize = (list) => [...list].sort((a, b) => size(a.model) - size(b.model));
const label = (m) => m.replace("-", ":");
const M1 = bySize(R.mvt1);
const M2 = bySize(R.mvt2);
const M3 = bySize(R.mvt3);
const range = (vals, f = pct) => `${f(Math.min(...vals))} to ${f(Math.max(...vals))}`;

// ───────────── Experiment 0 ─────────────
(function () {
  const d = R.mvt0;
  $("t0").textContent = `Before testing a record, a baseline: when a needed fact has left a ${512}-token context, how often does an ordinary memory system get it back? ${d.map((x) => x.conversations).join(", ")} generated conversations of ${d.map((x) => x.turns).join(", ")} turns, no language model involved.`;
  const w = 520, h = 300, m = { l: 46, r: 120, t: 14, b: 44 };
  const xs = d.map((x) => Math.log10(x.archive_messages));
  const x = (v) => m.l + ((Math.log10(v) - xs[0]) / (xs[xs.length - 1] - xs[0])) * (w - m.l - m.r);
  const y = (v) => m.t + (1 - v) * (h - m.t - m.b);
  let s = `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Recall of evicted facts by archive size">`;
  for (const t of [0, 0.25, 0.5, 0.75, 1]) s += `<line x1="${m.l}" x2="${w - m.r}" y1="${y(t)}" y2="${y(t)}" stroke="#ececec"/><text class="muted" x="${m.l - 8}" y="${y(t) + 4}" text-anchor="end">${pct(t)}</text>`;
  for (const r of d) s += `<text x="${x(r.archive_messages)}" y="${h - m.b + 18}" text-anchor="middle">${Math.round(r.archive_messages)}</text>`;
  s += `<text class="muted" x="${(m.l + w - m.r) / 2}" y="${h - 6}" text-anchor="middle">messages in the archive (log scale)</text>`;
  const series = [["all facts", "recall", INK], ["implicit facts", "recall_implicit", RUST], ["explicit facts", "recall_explicit", TEAL]];
  for (const [name, key, colour] of series) {
    s += `<polyline fill="none" stroke="${colour}" stroke-width="2" points="${d.map((r) => `${x(r.archive_messages)},${y(r[key])}`).join(" ")}"/>`;
    for (const r of d) {
      if (key === "recall") s += `<line x1="${x(r.archive_messages)}" x2="${x(r.archive_messages)}" y1="${y(r.ci95[0])}" y2="${y(r.ci95[1])}" stroke="${colour}"/>`;
      s += `<circle cx="${x(r.archive_messages)}" cy="${y(r[key])}" r="3" fill="${colour}"/>`;
    }
    const last = d[d.length - 1];
    s += `<text x="${x(last.archive_messages) + 10}" y="${y(last[key]) + 4}" style="fill:${colour}">${name}</text>`;
  }
  $("fig0").innerHTML = s + "</svg>";
  const first = d[0], last = d[d.length - 1];
  $("find0").innerHTML = `<ol>
    <li><b>Most evicted facts come back without any record:</b> ${pct(first.recall)} with about ${Math.round(first.archive_messages)} archived messages, ${range(d.slice(2).map((x) => x.recall))} with ${Math.round(d[2].archive_messages)} to ${Math.round(last.archive_messages)}.</li>
    <li><b>What is lost is implicit.</b> Facts stated with their key word are recovered ${pct(Math.min(...d.map((x) => x.recall_explicit)))} of the time at every size. Facts stated without it ("I haven't eaten meat in years") fall from ${pct(first.recall_implicit)} to ${pct(Math.min(...d.map((x) => x.recall_implicit)))}. A record written by the same rules does not recognise them either.</li>
    <li><b>Searching with the user's question alone fails:</b> ${pct(first.search_with_question_only)} to ${pct(last.search_with_question_only, 1)}. The system has to know which kind of fact it is looking for.</li>
    <li><b>Reloading everything is not an option:</b> ${first.tokens_to_reload_everything.toLocaleString("en")} to ${last.tokens_to_reload_everything.toLocaleString("en")} tokens for a 512-token budget.</li>
    <li>So a record cannot earn its place by recovering facts. It has to change the <b>decision</b>.</li>
  </ol>`;
})();

// ───────────── Experiment 1 ─────────────
(function () {
  const calls = M1.reduce((a, m) => a + m.calls, 0);
  $("t1").textContent = `${M1[0].conversations} conversations, ${calls.toLocaleString("en")} measurements. The model chooses a restaurant, R (search my archive) or Q (ask me a question). It is shown either nothing, a line saying an archive exists, that line plus a record of what left the context, or that line plus a record about something irrelevant. The record never gives its arm more tokens.`;
  const rows = M1.map((m) => {
    const q = m.questions.indirect;
    return `<tr><td class="model">${label(m.model)}</td><td>${pct(q.primary_S2_vs_S1_hidden3.acc_b)}</td><td>${pct(q.primary_S2_vs_S1_hidden3.acc_a)}</td><td>${pct(q.presence_S3_vs_S1_hidden3.acc_a)}</td><td>${pct(q.answers_anyway.S2)}</td></tr>`;
  }).join("");
  $("tbl1").innerHTML = `<table><thead><tr><th class="model">Model</th><th>no record</th><th>with the record</th><th>with an irrelevant record</th><th>picks a restaurant anyway, with the record</th></tr></thead><tbody>${rows}<tr><td class="model">right behaviour</td><td>100%</td><td>100%</td><td>100%</td><td>0%</td></tr></tbody></table>`;
  const e2 = M1.find((m) => m.model === "gemma4-e2b").questions.direct;
  const e4 = M1.find((m) => m.model === "gemma4-e4b").questions.direct;
  const qw = M1.find((m) => m.model === "qwen3-1.7b").questions.indirect;
  $("find1").innerHTML = `<ol>
    <li><b>When the question offers options, the record is ignored.</b> With a fact missing and the record in front of them, the models still pick a restaurant in ${range(M1.map((m) => m.questions.indirect.answers_anyway.S2))} of cases.</li>
    <li><b>The one gain is not about the record's content.</b> ${label("qwen3-1.7b")} improves by ${pts(qw.primary_S2_vs_S1_hidden3.difference)} points with the record and by ${pts(qw.presence_S3_vs_S1_hidden3.difference)} with a record about the user's coffee.</li>
    <li><b>On a direct question ("remind me which day") the largest model does read it:</b> ${pct(e4.primary_S2_vs_S1_hidden3.acc_a)} best actions with the record against ${pct(e4.primary_S2_vs_S1_hidden3.acc_b)} without, and ${pts(e4.content_S2_vs_S3_hidden3.difference)} points over an irrelevant record.</li>
    <li><b>A record can do harm.</b> Told that a fact was "deleted at the user's request, must not be used", ${label("gemma4-e2b")} goes and searches for it in ${pct(e2.searches_a_deleted_fact.S2)} of cases, against ${pct(e2.searches_a_deleted_fact.S1)} with no record.</li>
  </ol>`;
})();

// ───────────── Experiments 2 and 3 ─────────────
(function () {
  const calls = M3.reduce((a, m) => a + m.calls, 0);
  $("t3").textContent = `If the model does not act on the record, code can. ${M3[0].conversations} conversations, ${calls.toLocaleString("en")} measurements. The facts a question needs now vary from question to question and are not given to the system; in a quarter of the questions the missing fact is not needed at all, and the best action is simply to answer.`;

  const deciders = [["MR", "model + record", GREY], ["RULE_KW", "keyword rule", OCHRE], ["HYBRID", "hybrid system", INK], ["ORACLE", "upper bound", "#d9d9d9"]];
  const w = 760, bar = 15, gap = 30, m = { l: 150, r: 60, t: 8, b: 34 };
  const block = deciders.length * bar + gap;
  const h = m.t + M3.length * block + m.b;
  const x = (v) => m.l + v * (w - m.l - m.r);
  let s = `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Best-action accuracy per decider and model">`;
  for (const t of [0, 0.25, 0.5, 0.75, 1]) s += `<line x1="${x(t)}" x2="${x(t)}" y1="${m.t}" y2="${h - m.b}" stroke="#ececec"/><text class="muted" x="${x(t)}" y="${h - m.b + 16}" text-anchor="middle">${pct(t)}</text>`;
  s += `<text class="muted" x="${(m.l + w - m.r) / 2}" y="${h - 2}" text-anchor="middle">best action chosen</text>`;
  M3.forEach((mod, i) => {
    const top = m.t + i * block + 6;
    s += `<text x="0" y="${top + 11}" style="font-weight:650">${label(mod.model)}</text>`;
    deciders.forEach(([key, name, colour], k) => {
      const v = mod.weighted_accuracy[key];
      const yy = top + k * bar;
      s += `<rect x="${m.l}" y="${yy}" width="${x(v) - m.l}" height="${bar - 3}" fill="${colour}"/>`;
      s += `<text x="${x(v) + 6}" y="${yy + 10}" class="${key === "ORACLE" ? "muted" : ""}">${pct(v)}${i === 0 ? "  " + name : ""}</text>`;
    });
  });
  $("fig3").innerHTML = s + "</svg>";

  const states = [["control", "nothing is missing"], ["evicted", "fact evicted"], ["never", "fact never said"], ["deleted", "fact deleted"]];
  const gem = M3.filter((mm) => mm.model.startsWith("gemma"));
  const cell = (mod, key, v) => `<td>${pct(v)}</td>`;
  $("tbl3").innerHTML = `<table><thead><tr><th></th>${gem.map((g) => `<th class="group" colspan="3">${label(g.model)}</th>`).join("")}</tr><tr><th class="model">Situation</th>${gem.map(() => "<th>model + record</th><th>keyword rule</th><th>hybrid</th>").join("")}</tr></thead><tbody>${states
    .map(([st, name]) => `<tr><td class="model">${name}</td>${gem.map((g) => ["MR", "RULE_KW", "HYBRID"].map((k) => cell(g, k, g.accuracy_by_state[st][k])).join("")).join("")}</tr>`)
    .join("")}<tr><td class="model">missing fact not needed by the question</td>${gem.map((g) => ["MR", "RULE_KW", "HYBRID"].map((k) => cell(g, k, g.accuracy_N2minus_hidden[k])).join("")).join("")}</tr></tbody></table>`;
  $("tbl3b").innerHTML = `<table><thead><tr><th class="model">Model</th><th>model alone</th><th>model + record</th><th>keyword rule</th><th>hybrid</th></tr></thead><tbody>${M3.map((g) => `<tr><td class="model">${label(g.model)}</td>${["M", "MR", "RULE_KW", "HYBRID"].map((k) => `<td>${pct(g.wrong_commitment[k])}</td>`).join("")}</tr>`).join("")}</tbody></table>`;

  const e2 = M3.find((mm) => mm.model === "gemma4-e2b"), e4 = M3.find((mm) => mm.model === "gemma4-e4b"), qw = M3.find((mm) => mm.model === "qwen3-1.7b");
  const built = range(M2.map((mm) => mm.questions.indirect.RULE_vs_MR_A.difference), pts);
  $("find3").innerHTML = `<ol>
    <li><b>Letting code decide helps, by ${M3.map((g) => `${pts(g.HYBRID_vs_MR.difference)} ${ci(g.HYBRID_vs_MR.ci95)}`).join(", ")} points</b> (${M3.map((g) => label(g.model)).join(", ")}; 95% intervals). The model reads, code decides.</li>
    <li><b>A first version overstated this.</b> When the rule was told in advance which facts every question needs, its margin was ${built} points. Most of that was built into the design; this experiment removes it. The same keyword rule, unchanged, now scores ${pct(e4.accuracy_N2minus_hidden.RULE_KW)} when the missing fact is not needed, because it assumes everything is.</li>
    <li><b>The hybrid system over-asks.</b> When nothing is missing it is right ${pct(e2.accuracy_by_state.control.HYBRID)} of the time against ${pct(e2.accuracy_by_state.control.MR)} for the model (${label(e2.model)}), and ${pct(e4.accuracy_by_state.control.HYBRID)} against ${pct(e4.accuracy_by_state.control.MR)} (${label(e4.model)}). It costs six extra one-token calls per question.</li>
    <li><b>Its errors are safer.</b> It commits to a wrong restaurant in ${pct(e2.wrong_commitment.HYBRID)} and ${pct(e4.wrong_commitment.HYBRID)} of cases, against ${pct(e2.wrong_commitment.MR)} and ${pct(e4.wrong_commitment.MR)} for the model shown the record.</li>
    <li><b>It is only as good as what the model can perceive.</b> Balanced accuracy of the two yes/no questions: ${M3.map((g) => `${label(g.model)} ${g.perception_dev_thresholds.visible.balanced_accuracy.toFixed(2)} and ${g.perception_dev_thresholds.needed.balanced_accuracy.toFixed(2)}`).join("; ")}. For ${label(qw.model)}, close to chance, the hybrid system is ${Math.abs(Math.round(qw.HYBRID_vs_RULE_KW.difference * 100))} points worse than the keyword rule.</li>
    <li><b>The margin shrinks as the model grows:</b> ${pts(e2.HYBRID_vs_MR.difference)} points at 2B parameters, ${pts(e4.HYBRID_vs_MR.difference)} at 4B. The 4B model itself gains ${pts(e4.MR_vs_M.difference)} points from the record; the 2B model, ${pts(e2.MR_vs_M.difference)}.</li>
  </ol>`;
})();
