// GameScope website. Draws everything from window.GAMESCOPE, which dashboard/export.py writes.
// The Dota 2 results are in window.GAMESCOPE_DOTA, in the same shape.
"use strict";

const patches = window.GAMESCOPE.patches; // newest first
const ranked = patches.filter((p) => p.verdict).sort((a, b) => b.verdict.effect - a.verdict.effect);
const main = document.getElementById("main");
const tip = document.getElementById("tip");
const DOTA_REPORT = "https://github.com/yush08/GameScope/blob/main/docs/dota_7.41f.md";
const REPORT = "https://github.com/yush08/GameScope/blob/main/docs/tekken_ranking.md";
const ARROW =
  '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 12 12 4M5 4h7v7" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const KIND = { buff: "Buffed", nerf: "Nerfed", mixed: "Mixed", none: "Not changed" };
let showAll = false;
const dota = window.GAMESCOPE_DOTA.patches;
const isDota = (patch) => dota.includes(patch);
const findPatch = (tab, version) =>
  tab === "dota"
    ? (dota.find((p) => p.version === version) ?? dota[0])
    : (patches.find((p) => p.version === version) ?? patches.find((p) => p.version === "1.04") ?? patches[0]);

const signed = (n, digits = 1) => {
  const text = (Math.abs(n) + 1e-9).toFixed(digits); // so that 2.65 rounds up to 2.7
  return Number(text) === 0 ? text : (n > 0 ? "+" : "\u2212") + text;
};
const day = (iso, options = { month: "short", day: "numeric", year: "numeric" }) =>
  new Date(iso + "T00:00Z").toLocaleDateString("en-US", { timeZone: "UTC", ...options });
const link = (version, name, tab = "patch") => `#${tab}/${version}${name ? "/" + encodeURIComponent(name) : ""}`;
const isClear = (c) => c.low > 0 || c.high < 0;
// Already moving the same way, at half the size or more, before the patch came out.
const wasDrifting = (c) => c.drift * c.effect > 0 && Math.abs(c.drift) >= Math.abs(c.effect) / 2;
const tipOf = (title, pairs) =>
  `data-tip="${`<b>${title}</b>${pairs.map(([k, v]) => `<div><span>${k}</span><span>${v}</span></div>`).join("")}`.replaceAll('"', "&quot;")}"`;
const pips = (on, of) =>
  `<div class="pips" aria-hidden="true">${Array.from({ length: of }, (_, i) => `<i${i < on ? ' class="on"' : ""}></i>`).join("")}</div>`;

function scale(rows, extra = []) {
  const values = rows.flatMap((r) => [r.low, r.high]).concat(extra, 0);
  const low = Math.min(...values);
  const high = Math.max(...values);
  const pad = (high - low) * 0.04;
  const step = [0.5, 1, 2, 5].find((s) => (high - low) / s <= 6) ?? 10;
  const ticks = [];
  for (let t = Math.ceil((low - pad) / step) * step; t <= high + pad; t += step) ticks.push(t);
  const at = (value) => ((value - low + pad) / (high - low + 2 * pad)) * 100;
  return { at, ticks, step };
}

const gridlines = ({ at, ticks }) =>
  ticks.map((t) => `<i class="tick${t === 0 ? " zero" : ""}" style="left:${at(t)}%"></i>`).join("");
const interval = (s, r) =>
  `<i class="range" style="left:${s.at(r.low)}%;width:${s.at(r.high) - s.at(r.low)}%"></i><i class="dot" style="left:${s.at(r.effect)}%"></i>`;
const axis = (s, after) =>
  `<div class="row axis" aria-hidden="true"><span></span><span class="track">${s.ticks
    .map((t) => `<span style="left:${s.at(t)}%">${signed(t, s.step < 1 ? 1 : 0)}</span>`)
    .join("")}</span>${after}</div>`;

function overview() {
  const worked = ranked.filter((p) => p.verdict.result === "worked").length;
  const best = patches.find((p) => p.verdict?.evidence === "Strong") ?? ranked[0];
  const size = (p) => p.characters.reduce((sum, c) => sum + c.matches, 0) / 2;
  const total = patches.reduce((sum, p) => sum + size(p), 0);
  const largest = Math.max(...patches.map(size));
  const s = scale(ranked.map((p) => p.verdict), ranked.map((p) => p.verdict.fake));

  const rows = ranked
    .map(({ version, released, verdict: v }) => {
      const good = v.result === "worked";
      const label = good ? "Worked" : v.result === "backfired" ? "Backfired" : "No clear effect";
      const about = tipOf(`Patch ${version}`, [
        ["Effect, points", signed(v.effect, 2)],
        ["95% range", `${signed(v.low, 2)} to ${signed(v.high, 2)}`],
        ["At a fake date", signed(v.fake, 2)],
        ["Moved as intended", `${v.moved} of ${v.targeted}`],
        ["Compared with", `${v.untouched} characters`],
      ]);
      return `<a class="row ${good ? "worked" : "unclear"}" href="${link(version)}" ${about}>
        <span class="name"><b>${version}</b><span>${day(released, { month: "short", year: "numeric" })}</span></span>
        <span class="track">${gridlines(s)}${interval(s, v)}<i class="fake" style="left:${s.at(v.fake)}%"></i></span>
        <span class="num">${signed(v.effect, 2)}</span>
        <span class="verdict"><span class="pill${good ? " yes" : ""}">${label}${v.evidence ? `, ${v.evidence.toLowerCase()}` : ""}</span></span>
      </a>`;
    })
    .join("");

  const moves = patches
    .flatMap((p) => p.characters.map((c) => ({ ...c, version: p.version })))
    .filter((c) => c.kind !== "none" && isClear(c))
    .sort((a, b) => Math.abs(b.effect) - Math.abs(a.effect))
    .slice(0, 6)
    .map(
      (c) => `<a class="move ${c.kind}" href="${link(c.version, c.name)}">
        <b>${c.name} <span class="kind">${KIND[c.kind]}</span></b><span class="value">${signed(c.effect)}</span>
        <span class="small muted">${c.version}${wasDrifting(c) ? ", already moving before" : ""}</span></a>`,
    )
    .join("");

  main.innerHTML = `
    <section class="intro">
      <h1>Which Tekken 8 patches actually worked?</h1>
      <p>A buffed character should win more, and a nerfed one less. <strong>${worked} of ${ranked.length} balance patches
        did that, but only ${best.version} with strong evidence.</strong> See also <a href="#dota">a Dota 2 patch</a> and <a href="#reviews">what players said</a>.</p>
    </section>
    <div class="grid">
      <section class="card stat s4">
        <h2>Patches that worked</h2>
        <div class="foot"><p class="big">${worked}<small>of ${ranked.length}</small></p>${pips(worked, ranked.length)}</div>
      </section>
      <a class="card stat s4 accent" href="${link(best.version)}">
        <span class="head" style="margin:0"><span><h2>Strongest result: ${best.version}</h2>
          <span class="small muted">${best.verdict.moved} of ${best.verdict.targeted} characters moved as intended</span></span>
          <span class="go">${ARROW}</span></span>
        <span class="foot"><span class="big">${signed(best.verdict.effect, 2)}<small>points of win rate</small></span>
          ${pips(best.verdict.moved, best.verdict.targeted)}</span>
      </a>
      <section class="card stat s4">
        <div><h2>Ranked matches compared</h2><span class="small muted">Two weeks either side of ${patches.length} patches</span></div>
        <div class="foot"><p class="big">${(total / 1e6).toFixed(1)}<small>million</small></p>
          <div class="bars">${[...patches]
            .reverse()
            .map((p) => `<i style="height:${(size(p) / largest) * 100}%" ${tipOf(`Patch ${p.version}`, [["Matches", `${(size(p) / 1e6).toFixed(1)} million`]])}></i>`)
            .join("")}</div></div>
      </section>
      <section class="card s8 rank">
        <div class="head"><div><h2>The ranking</h2>
          <p>How far each patch moved its characters in the intended direction, in points of win rate, compared with
          characters it left alone. The patch worked if its whole line is right of zero.</p></div></div>
        <div class="rows">${rows}${axis(s, '<span></span><span class="verdict"></span>')}</div>
        <div class="legend"><span class="worked"><i></i>Worked</span><span class="unclear"><i></i>No clear effect</span>
          <span><i class="diamond"></i>Same test at a fake date a week earlier. It should be near zero.</span></div>
      </section>
      <section class="card s4 wide">
        <div class="head"><div><h2>Biggest moves</h2><p>Change in win rate, in points. Choose one to see it day by day.</p></div></div>
        <div class="moves">${moves}</div>
      </section>
    </div>`;
}

// The real result beside the fake-date one, so it is never seen without its check.
function dotaCards({ verdict: v, matches, characters }) {
  const average = (kind) => {
    const moved = characters.filter((c) => c.kind === kind).map((c) => c.effect);
    return signed(moved.reduce((a, b) => a + b, 0) / moved.length, 2);
  };
  const card = (title, about, value, low, high) => `<section class="card stat s4">
      <div><h2>${title}</h2><span class="small muted">${about}</span></div>
      <p class="big">${signed(value, 2)}<small>${signed(low, 2)} to ${signed(high, 2)}</small></p></section>`;
  return `
    ${card("Effect of the patch", "Points of win rate in the intended direction, with the 95% range", v.effect, v.low, v.high)}
    ${card("Same test at a fake date", "One week before the patch. It should be near zero", v.fake, v.fakeLow, v.fakeHigh)}
    <section class="card stat s4"><div><h2>Matches compared</h2><span class="small muted">All Pick, two weeks either side</span></div>
      <p class="big">${Math.round(matches / 1000)}<small>thousand</small></p></section>
    <section class="card s12"><div class="head" style="margin:0"><div><h2>The nerfs worked, the buffs did not show</h2>
      <p>Nerfed heroes moved ${average("nerf")} points on average, and buffed heroes ${average("buff")}. The fake date leans the
        same way a little, so part of the effect may be drift.</p></div><a class="button" style="margin:0" href="${DOTA_REPORT}">Read the full report</a></div></section>`;
}

function patchPage(tab, version, name) {
  const patch = findPatch(tab, version);
  const isHeroes = isDota(patch);
  const [one, many] = isHeroes ? ["hero", "heroes"] : ["character", "characters"];
  const changed = patch.characters.filter((c) => c.kind !== "none");
  const strongest = [...changed].sort((a, b) => Math.abs(b.effect) - Math.abs(a.effect))[0];
  const chosen = patch.characters.find((c) => c.name === name) ?? strongest;
  const listed = (showAll || chosen.kind === "none" ? patch.characters : changed).toSorted((a, b) => b.effect - a.effect);
  const all = listed.length > changed.length;
  const s = scale(listed);
  const v = patch.verdict;
  const good = v?.result === "worked";
  const counts = ["buff", "nerf", "mixed"]
    .map((kind) => [changed.filter((c) => c.kind === kind).length, KIND[kind].toLowerCase()])
    .filter(([n]) => n)
    .map(([n, text]) => `${n} ${text}`)
    .join(", ");

  const outcome = { worked: "It worked", backfired: "It backfired" }[v?.result] ?? "It had no clear effect";
  main.innerHTML = `
    ${isHeroes && dota.length === 1 ? "" : `<nav class="picker" aria-label="Patch">${(isHeroes ? dota : patches)
      .map((p) => `<a href="${link(p.version, "", tab)}"${p === patch ? ' aria-current="page"' : ""}>${p.version}</a>`)
      .join("")}</nav>`}
    <section class="intro">
      <h1>${isHeroes ? "Dota 2 patch" : "Patch"} ${patch.version}</h1>
      <p>${day(patch.released)}. ${counts}. ${
        v
          ? `<strong>${outcome}${good && v.evidence ? `, with ${v.evidence.toLowerCase()} evidence` : ""}.</strong> ${v.moved} of ${v.targeted} buffed or nerfed ${many} moved the right way. The average move, counting all ${v.targeted}, was ${signed(v.effect, 2)} points.`
          : "<strong>Not ranked,</strong> because its changes had no single direction."
      }</p>
    </section>
    <div class="grid">${isHeroes ? dotaCards(patch) : ""}
      <section class="card s7 chars">
        <div class="head"><div><h2>Change in win rate by ${one}</h2>
          <p>Two weeks after against two weeks before, in points, compared with unchanged ${many}. If a line
          crosses zero, the change could be chance.</p></div>
          <label class="switch"><input type="checkbox" role="switch"${all ? " checked" : ""}>Show unchanged ${many}</label></div>
        <div class="rows">${listed
          .map(
            (c) => `<button type="button" class="row ${c.kind}" data-name="${c.name}" aria-pressed="${c === chosen}"
              ${tipOf(c.name, [["Effect, points", signed(c.effect)], ["95% range", `${signed(c.low)} to ${signed(c.high)}`], ["Drift before the patch", signed(c.drift)]])}>
              <span class="name"><b>${c.name}</b>${c.kind === "none" ? "" : `<span class="kind">${KIND[c.kind]}</span>`}</span>
              <span class="track">${gridlines(s)}${interval(s, c)}</span><span class="num">${signed(c.effect)}</span></button>`,
          )
          .join("")}${axis(s, "<span></span>")}</div>
      </section>
      <section class="card s5 detail" aria-live="polite"></section>
    </div>`;

  detail(patch, chosen);
  main.querySelector(".switch input").addEventListener("change", (event) => {
    showAll = event.target.checked;
    const row = main.querySelector('[aria-pressed="true"]');
    const keep = showAll || !row.classList.contains("none") ? row.dataset.name : undefined;
    history.replaceState(null, "", link(patch.version, keep, tab));
    patchPage(tab, patch.version, keep);
    main.querySelector(".switch input").focus();
  });
  main.querySelector(".chars .rows").addEventListener("click", (event) => {
    const row = event.target.closest("[data-name]");
    if (!row) return;
    main.querySelector('[aria-pressed="true"]')?.setAttribute("aria-pressed", "false");
    row.setAttribute("aria-pressed", "true");
    history.replaceState(null, "", link(patch.version, row.dataset.name, tab));
    detail(patch, patch.characters.find((c) => c.name === row.dataset.name));
    if (innerWidth <= 1020) main.querySelector(".detail").scrollIntoView({ block: "start" });
  });
  main.querySelector(".picker [aria-current]")?.scrollIntoView({ block: "nearest", inline: "center" });
}

function detail(patch, c) {
  const box = main.querySelector(".detail");
  const picks = Math.round((c.picks / c.picksBefore - 1) * 100);
  const note = wasDrifting(c) && isClear(c)
    ? `<p class="note"><b>Be careful with this one.</b> ${c.name} was already moving the same way before the patch (${signed(c.drift)} points a week earlier), so the patch may not be the main cause.</p>`
    : "";
  box.className = `card s5 detail ${c.kind}`;
  box.innerHTML = `
    <div class="head" style="margin-bottom:4px"><h3>${c.name}</h3><span class="kind" style="font-size:13px;padding:4px 12px">${KIND[c.kind]}</span></div>
    <p class="muted">${c.summary || "No balance changes in this patch"}.</p>
    <dl class="facts">
      <div><dt>Effect</dt><dd>${signed(c.effect)}<small>${isClear(c) ? "points, clear" : "points, could be chance"}</small></dd></div>
      <div><dt>Win rate</dt><dd>${c.after.toFixed(1)}%<small>from ${c.before.toFixed(1)}%</small></dd></div>
      <div><dt>Picks</dt><dd>${signed(picks, 0)}%<small>${c.picks.toFixed(1)}% of all picks</small></dd></div>
    </dl>
    <h2 style="font-size:15px;margin-bottom:10px">${isDota(patch) ? "Win rate every two days, %" : "Daily win rate, %"}</h2>
    <div class="plot"></div>${note}
    <p class="small muted" style="margin-top:14px">Flat lines are the averages before and after. ${isDota(patch) ? "These" : "Daily"} figures are not
      adjusted for skill, so they can differ slightly from the win rates above.</p>`;
  plot(box.querySelector(".plot"), patch, c);
}

function plot(box, patch, c) {
  const games = c.daily.map((d) => d[1]).sort((a, b) => a - b);
  const enough = games[Math.floor(games.length / 2)] / 2; // the first and last days are partial
  const days = c.daily
    .filter((d) => d[1] >= enough)
    .map(([date, played, wins]) => ({ date, played, wins, rate: (wins / played) * 100, t: Date.parse(date) }));
  const width = box.clientWidth;
  const height = box.clientHeight;
  const [left, right, top, bottom] = [34, 8, 20, 26];
  const release = Date.parse(patch.released);
  const low = Math.floor(Math.min(...days.map((d) => d.rate)));
  const high = Math.ceil(Math.max(...days.map((d) => d.rate)));
  const step = high - low > 8 ? 4 : high - low > 4 ? 2 : 1;
  const first = days[0].t;
  const last = days.at(-1).t;
  const x = (t) => left + ((t - first) / (last - first)) * (width - left - right);
  const y = (r) => top + ((high - r) / (high - low)) * (height - top - bottom);
  const path = (list) => list.map((d, i) => `${i ? "L" : "M"}${x(d.t).toFixed(1)} ${y(d.rate).toFixed(1)}`).join("");
  const mean = (list) => (list.reduce((n, d) => n + d.wins, 0) / list.reduce((n, d) => n + d.played, 0)) * 100;
  const before = days.filter((d) => d.t < release);
  const after = days.filter((d) => d.t >= release);
  const flat = (list, color) =>
    `<line x1="${x(list[0].t)}" x2="${x(list.at(-1).t)}" y1="${y(mean(list))}" y2="${y(mean(list))}" stroke="${color}" stroke-width="2" opacity=".45"/>`;

  let lines = "";
  for (let r = Math.ceil(low / step) * step; r <= high; r += step)
    lines += `<line x1="${left}" x2="${width - right}" y1="${y(r)}" y2="${y(r)}" stroke="rgb(255 255 255 / .08)"/><text x="${left - 8}" y="${y(r) + 4}" text-anchor="end">${r}</text>`;
  const labels = [days[0], days.at(-1)]
    .map((d, i) => `<text x="${x(d.t)}" y="${height - 4}" text-anchor="${i ? "end" : "start"}">${day(d.date, { month: "short", day: "numeric" })}</text>`)
    .join("");

  box.innerHTML = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${c.name}'s win rate averaged ${mean(before).toFixed(1)}% before patch ${patch.version} and ${mean(after).toFixed(1)}% after">
    ${lines}${labels}
    <line x1="${x(release)}" x2="${x(release)}" y1="${top - 6}" y2="${height - bottom}" stroke="rgb(255 255 255 / .4)" stroke-dasharray="3 4"/>
    <text x="${x(release) + 7}" y="${top - 6}" dominant-baseline="middle">Patch ${patch.version}</text>
    ${flat(before, "var(--plain)")}${flat(after, "var(--c)")}
    <path d="${path(before)}L${x(after[0].t)} ${y(after[0].rate)}" fill="none" stroke="var(--plain)" stroke-width="2" stroke-linejoin="round"/>
    <path d="${path(after)}" fill="none" stroke="var(--c)" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>
    <g class="cursor" visibility="hidden"><line y1="${top}" y2="${height - bottom}" stroke="rgb(255 255 255 / .35)"/><circle r="5" fill="var(--text)" stroke="var(--card)" stroke-width="2"/></g></svg>`;

  const cursor = box.querySelector(".cursor");
  box.onpointermove = (event) => {
    const at = event.clientX - box.getBoundingClientRect().left;
    const d = days.reduce((a, b) => (Math.abs(x(b.t) - at) < Math.abs(x(a.t) - at) ? b : a));
    cursor.setAttribute("visibility", "visible");
    cursor.firstChild.setAttribute("x1", x(d.t));
    cursor.firstChild.setAttribute("x2", x(d.t));
    cursor.lastChild.setAttribute("cx", x(d.t));
    cursor.lastChild.setAttribute("cy", y(d.rate));
    showTip(`<b>${isDota(patch) ? "Two days from " : ""}${day(d.date)}</b><div><span>Win rate</span><span>${d.rate.toFixed(1)}%</span></div><div><span>Sampled matches</span><span>${d.played.toLocaleString("en-US")}</span></div>`, event.clientX, event.clientY);
  };
  box.onpointerleave = () => {
    cursor.setAttribute("visibility", "hidden");
    tip.hidden = true;
  };
}

// What the reviews of each game show, checked by hand against docs/site/data.js.
// The lead is added to the page's opening sentence where the numbers alone would mislead.
const REVIEW_LEADS = {
  "Dota 2": "But that rise came with the Steam Awards, not the patch, so no patch clearly changed what players said.",
};
const REVIEW_NOTES = {
  "Tekken 8": [
    ["Both season launches went badly", "After 2.00 and 3.00, unhappy English reviews mentioned balance or the patch far more often than before."],
    ["1.08.01 may not be about balance", "Unhappy English reviews were about twice as likely to mention stages, DLC or prices as before."],
    ["3.00.02 was mostly a recovery", "It only just passed the limit, and followed the fall after 3.00."],
  ],
  "Dota 2": [
    ["7.42\u2019s rise was the Steam Awards", "Positive reviews fell from about 67% to 62% after the patch. They jumped to around 80% only from November 23 to 30, the week of award nominations, then dropped back. The same jump came in November 2025 with no patch nearby."],
    ["The dip in March 2026 began before 7.41", "Reviews had already turned worse the day before that patch came out, and recovered within days."],
    ["Copied reviews are left out", "About 54,000 of 531,000 reviews used words posted 50 or more times that day, mostly \u201cThe Best Game\u201d. Nearly all were positive."],
  ],
};

function reviewsPage(name) {
  const games = window.GAMESCOPE.reviews;
  const chosen = games.find((g) => g.game === name) ?? games[0];
  const { game, patches: rows, weekly, limit, typical, ordinaryDates } = chosen;
  const isTekken = game === "Tekken 8";
  const unusual = rows.filter((r) => r.verdict !== "usual range");
  const falls = unusual.filter((r) => r.change < 0).sort((a, b) => a.change - b.change);
  const worked = rows.filter((r) => ranked.some((p) => p.version === r.version && p.verdict.result === "worked"));
  const quiet = worked.filter((r) => r.verdict === "usual range").length;
  const percent = (n) => `${Math.round(n)}%`;
  const at = (share) => share / 0.9; // the track runs from 0 to 90%
  const ticks = [0, 20, 40, 60, 80];

  const list = rows
    .map((r) => {
      const odd = r.verdict !== "usual range";
      const known = isTekken && patches.some((p) => p.version === r.version);
      const about = tipOf(`Patch ${r.version}`, [
        ["Positive before", percent(r.before)],
        ["Positive after", percent(r.after)],
        ["Reviews before", r.reviewsBefore.toLocaleString("en-US")],
        ["Reviews after", r.reviewsAfter.toLocaleString("en-US")],
        ...(r.others ? [["Another patch within two weeks", r.others]] : []),
      ]);
      const tag = known ? "a" : "div";
      return `<${tag} class="row ${odd ? "worked" : "unclear"}"${known ? ` href="${link(r.version)}"` : ""} ${about}>
        <span class="name"><b>${r.version}</b><span>${day(r.released, { month: "short", year: "numeric" })}</span></span>
        <span class="track">${ticks.map((t) => `<i class="tick" style="left:${at(t)}%"></i>`).join("")}
          <i class="range" style="left:${at(Math.min(r.before, r.after))}%;width:${at(Math.abs(r.change))}%"></i>
          <i class="was" style="left:${at(r.before)}%"></i><i class="dot" style="left:${at(r.after)}%"></i></span>
        <span class="num">${signed(r.change, 0)}</span>
        <span class="verdict"><span class="pill${odd ? " yes" : ""}">${{ "unusual fall": "Unusual fall", "unusual rise": "Unusual rise" }[r.verdict] ?? "Usual range"}</span></span>
      </${tag}>`;
    })
    .join("");

  const biggest = falls[0] ?? [...rows].sort((a, b) => Math.abs(b.change) - Math.abs(a.change))[0];
  const notes = REVIEW_NOTES[game] ?? [];
  main.innerHTML = `
    ${games.length > 1 ? `<nav class="picker" aria-label="Game">${games.map((g) => `<a href="#reviews/${encodeURIComponent(g.game)}"${g === chosen ? ' aria-current="page"' : ""}>${g.game}</a>`).join("")}</nav>` : ""}
    <section class="intro">
      <h1>What did players say after each patch?</h1>
      <p><strong>${unusual.length || "None"} of ${rows.length} ${game} patches moved Steam reviews more than usual${
        falls.length ? `, and ${falls.length === unusual.length ? "all" : falls.length} of those were falls` : ""
      }.</strong> The ${falls.length ? "sharpest fall" : "largest change"} came after ${biggest.version}: positive reviews went
        from ${percent(biggest.before)} to ${percent(biggest.after)}. ${REVIEW_LEADS[game] ?? ""}</p>
    </section>
    <div class="grid">
      <section class="card s12"><div class="head"><div><h2>Positive reviews, week by week</h2>
        <p>Share of new Steam reviews that recommend ${game}.${unusual.length ? " Dashed lines mark the patches where reviews moved more than usual." : ""}</p></div></div>
        <div class="plot timeline"></div></section>
      <section class="card s8 rank">
        <div class="head"><div><h2>Before and after each patch</h2><p>Share of positive reviews in the two weeks before
          and the two weeks after. The last number is the change, in percentage points.</p></div></div>
        <div class="rows">${list}<div class="row axis" aria-hidden="true"><span></span><span class="track">${ticks
          .map((t) => `<span style="left:${at(t)}%">${t}%</span>`)
          .join("")}</span><span></span><span class="verdict"></span></div></div>
        <div class="legend"><span><i class="ring"></i>Before</span><span class="worked"><i></i>After, unusual change</span>
          <span class="unclear"><i></i>After, usual range</span></div>
      </section>
      <section class="card s4 wide"><div class="head"><h2>How to read this</h2></div>
        <ul class="plain">
          ${isTekken ? `<li><b>Good balance didn\u2019t win praise</b>${quiet === worked.length ? `None of the ${worked.length}` : `Only ${worked.length - quiet} of the ${worked.length}`}
            patches that <a href="#overview">worked on win rates</a> moved reviews more than usual.</li>` : ""}
          ${notes.map(([title, text]) => `<li><b>${title}</b>${text}</li>`).join("")}
          <li><b>What counts as unusual</b>A change above ${limit.toFixed(0)} points. On ${ordinaryDates} dates with no patch nearby,
            95% of changes were smaller, and half were under ${typical.toFixed(1)}.</li>
          <li><b>What it can\u2019t show</b>Whether the patch was the cause. Reviewers can also change their vote later, and only the latest one is counted.</li>
        </ul></section>
    </div>`;
  timeline(main.querySelector(".timeline"), chosen, unusual);
}

function timeline(box, { game, weekly }, marked) {
  const weeks = weekly.map(([date, reviews, positive]) => ({ date, reviews, share: (positive / reviews) * 100, t: Date.parse(date) }));
  const width = box.clientWidth;
  const height = box.clientHeight;
  const [left, right, top, bottom] = [40, 8, 24, 26];
  const first = weeks[0].t;
  const last = weeks.at(-1).t;
  const x = (t) => left + ((t - first) / (last - first)) * (width - left - right);
  const y = (share) => top + (1 - share / 100) * (height - top - bottom);
  const grid = [0, 25, 50, 75, 100]
    .map((s) => `<line x1="${left}" x2="${width - right}" y1="${y(s)}" y2="${y(s)}" stroke="rgb(255 255 255 / .08)"/><text x="${left - 8}" y="${y(s) + 4}" text-anchor="end">${s}%</text>`)
    .join("");
  const years = [2025, 2026]
    .filter((year) => Date.parse(`${year}-01-01`) > first)
    .map((year) => `<text x="${x(Date.parse(`${year}-01-01`))}" y="${height - 4}" text-anchor="middle">${year}</text>`)
    .join("");
  const taken = []; // label spans so far; the largest changes choose their side first
  const marks = [...marked]
    .sort((a, b) => Math.abs(b.change) - Math.abs(a.change))
    .map((r) => {
      const at = x(Date.parse(r.released));
      const side = [[at + 2, at + 54, "start", 5], [at - 54, at - 2, "end", -5]].find(
        ([from, to]) => from >= 0 && to <= width && taken.every(([f, t]) => to < f || from > t),
      );
      if (side) taken.push(side);
      return `<line x1="${at}" x2="${at}" y1="${top - 6}" y2="${height - bottom}" stroke="rgb(255 255 255 / .4)" stroke-dasharray="3 4"/>${side ? `<text x="${at + side[3]}" y="${top - 10}" text-anchor="${side[2]}">${r.version}</text>` : ""}`;
    })
    .join("");
  box.innerHTML = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Weekly share of positive ${game} reviews. The numbers around each patch are listed below.">
    ${grid}${years}${marks}
    <path d="${weeks.map((w, i) => `${i ? "L" : "M"}${x(w.t).toFixed(1)} ${y(w.share).toFixed(1)}`).join("")}" fill="none" stroke="var(--text)" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>
    <circle class="cursor" r="5" fill="var(--text)" stroke="var(--card)" stroke-width="2" visibility="hidden"/></svg>`;
  const cursor = box.querySelector(".cursor");
  box.onpointermove = (event) => {
    const at = event.clientX - box.getBoundingClientRect().left;
    const w = weeks.reduce((a, b) => (Math.abs(x(b.t) - at) < Math.abs(x(a.t) - at) ? b : a));
    cursor.setAttribute("visibility", "visible");
    cursor.setAttribute("cx", x(w.t));
    cursor.setAttribute("cy", y(w.share));
    showTip(`<b>Week of ${day(w.date)}</b><div><span>Positive</span><span>${Math.round(w.share)}%</span></div><div><span>Reviews</span><span>${w.reviews.toLocaleString("en-US")}</span></div>`, event.clientX, event.clientY);
  };
  box.onpointerleave = () => {
    cursor.setAttribute("visibility", "hidden");
    tip.hidden = true;
  };
}

function method() {
  main.innerHTML = `
    <section class="intro">
      <h1>How the ranking was made</h1>
      <p>Win rates move all the time, so a change after a patch proves little by itself. These steps separate the patch
        from everything else.</p>
    </section>
    <div class="grid">
      <section class="card s4 method"><p class="step" style="color:inherit">1</p><h2>Compare before and after</h2>
        <p>Sampled ranked matches from the two weeks on each side of every patch, within five skill bands per region. Dota 2 uses medals instead.</p></section>
      <section class="card s4 method"><p class="step" style="color:inherit">2</p><h2>Subtract what everyone did</h2>
        <p>Characters the patch left alone show what would have happened anyway. Each change is measured against theirs.</p></section>
      <section class="card s4 wide method"><p class="step" style="color:inherit">3</p><h2>Try a fake patch date</h2>
        <p>The same test a week earlier should find nothing. No patch passed there, but most leaned slightly the
        intended way, so small effects may be partly drift.</p></section>
      <section class="card s7"><div class="head"><h2>What this can't tell you</h2></div>
        <ul class="plain">
          <li><b>Whether a patch made the game more fun</b>It only sees whether win rates moved the way the changes pointed.</li>
          <li><b>What happened after two weeks</b>Slower effects are missed.</li>
          <li><b>How much each change mattered</b>Buffs and nerfs were labelled by hand from the official notes, by counting moves.</li>
          <li><b>Anything about the biggest patches</b>1.05, 2.00, 2.01, 3.00 and 3.00.02 changed nearly everyone, which left too few characters to compare with.</li>
        </ul></section>
      <section class="card s5"><div class="head"><h2>How strong is the evidence?</h2></div>
        <ul class="plain">
          <li><b>Strong: 1.04</b>Five times its fake-date value, with a narrow range.</li>
          <li><b>Fair: 1.09.01</b>Over twice its fake-date value, but only three characters changed.</li>
          <li><b>Fair: Dota 2\u2019s 7.41f</b>Over twice its fake-date value too, but that value leans the same way.</li>
          <li><b>Weak: 2.00.02 and 2.03.01</b>Characters were already drifting the same way beforehand.</li>
        </ul><a class="button" href="${REPORT}">Read the full report</a></section>
    </div>`;
}

// Update by hand when something moves, along with the date.
const ROADMAP_UPDATED = "2026-12-28";
const ROADMAP = [
  ["In progress", [
    ["Hourly player counts", "Saving Steam player counts for five games. The forecast needs a few weeks of them."],
    ["AI analyst", "Turns a question in plain English into a safe, read-only database query. It is built, but its answers have not been scored yet."],
  ]],
  ["Planned", [
    ["More Dota 2 patches", "One patch says little about Dota 2 in general, so others need the same test."],
    ["Player-count forecast", "Predict each game\u2019s daily players, and show how far off the predictions were."],
    ["AI analyst accuracy", "Score its answers on questions with known answers, then publish the result."],
  ]],
  ["Done", [
    ["Tekken 8 patch ranking", "Eight patches ranked, each checked against a fake patch date."],
    ["Dota 2 patch 7.41f", "The same test on 801,000 Dota 2 matches: the nerfs worked, the buffs did not show."],
    ["Steam reviews", "1.2 million reviews of five games, and how those of Tekken 8 and Dota 2 moved after each patch."],
    ["Automatic checks", "Every code change rebuilds and tests the whole pipeline."],
    ["This website", "Every character\u2019s change and daily win rate, patch by patch."],
  ]],
];

function roadmap() {
  main.innerHTML = `
    <section class="intro">
      <h1>What\u2019s done and what\u2019s next</h1>
      <p><strong>GameScope is a work in progress.</strong> The Tekken 8 and Dota 2 results are finished. A player-count
        forecast comes next. Updated ${day(ROADMAP_UPDATED)}.</p>
    </section>
    <div class="grid">${ROADMAP.map(
      ([title, items], i) => `<section class="card s4${i === 2 ? " wide" : ""}">
        <div class="head"><h2>${title}</h2><span class="pill">${items.length}</span></div>
        <ul class="plain">${items.map(([name, text]) => `<li><b>${name}</b>${text}</li>`).join("")}</ul></section>`,
    ).join("")}</div>`;
}

function showTip(html, x, y) {
  tip.innerHTML = html;
  tip.hidden = false;
  const { width, height } = tip.getBoundingClientRect();
  tip.style.left = `${Math.max(8, Math.min(x + 16, innerWidth - width - 8))}px`;
  tip.style.top = `${y + 20 + height > innerHeight ? y - height - 14 : y + 20}px`;
}
document.addEventListener("pointermove", (event) => {
  if (event.target.closest?.(".plot")) return;
  const target = event.pointerType === "mouse" && event.target.closest?.("[data-tip]");
  if (target) showTip(target.dataset.tip, event.clientX, event.clientY);
  else tip.hidden = true;
});
document.addEventListener("focusin", (event) => {
  const target = event.target.matches(":focus-visible") && event.target.closest("[data-tip]");
  if (!target) return void (tip.hidden = true);
  const box = target.getBoundingClientRect();
  showTip(target.dataset.tip, box.left + box.width / 2, box.bottom - 12);
});

let shown = null;
function route() {
  const [tab, version, name] = location.hash.slice(1).split("/").map(decodeURIComponent);
  if (location.hash === "#main") return;
  const page = { patch: () => patchPage(tab, version, name), dota: () => patchPage(tab, version, name), reviews: () => reviewsPage(version), method, roadmap }[tab] ?? overview;
  tip.hidden = true;
  page();
  const current = page === overview ? "overview" : tab;
  for (const a of document.querySelectorAll("[data-tab]"))
    a.dataset.tab === current ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current");
  const tabs = document.querySelector(".tabs"); // on a phone the tabs scroll sideways
  const chosen = tabs.querySelector("[aria-current]");
  if (chosen) tabs.scrollLeft = chosen.offsetLeft - (tabs.clientWidth - chosen.clientWidth) / 2;
  if (shown !== null) scrollTo({ top: 0, behavior: "instant" });
  shown = current;
}
addEventListener("hashchange", route);
let lastWidth = innerWidth;
addEventListener("resize", () => {
  const box = main.querySelector(".plot");
  if (!box || innerWidth === lastWidth) return;
  lastWidth = innerWidth;
  if (box.matches(".timeline")) return route();
  const patch = findPatch(...location.hash.slice(1).split("/"));
  const name = main.querySelector('[aria-pressed="true"]').dataset.name;
  plot(box, patch, patch.characters.find((c) => c.name === name));
});

route();
