const DAYS = ["", "Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const fmt = (n) => Number(n).toLocaleString("en-US");
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function table(rows, cols) {
  const head = cols.map((c) => `<th class="${c.n ? "n" : ""}">${c.t}</th>`).join("");
  const body = rows.map((r) => "<tr>" + cols.map((c) => `<td class="${c.n ? "n" : ""}">${c.f ? c.f(r) : esc(r[c.k])}</td>`).join("") + "</tr>").join("");
  return `<table><tr>${head}</tr>${body}</table>`;
}

function bar(v, max) {
  return `<span class="bar" style="width:${Math.max(2, Math.round((160 * v) / max))}px"></span> ${fmt(v)}`;
}

function render(d) {
  const q = (k) => d.queries[k].rows;
  document.getElementById("label").textContent = d.label || "";
  const l = d.loaded || {};
  document.getElementById("meta").textContent =
    `Month ${d.month}, engine ${d.engine}: ${fmt(l.events || 0)} events from ${fmt(l.files || 0)} hourly files.`;

  const mix = q("01_event_mix");
  const mixMax = Math.max(...mix.map((r) => r.events));
  document.getElementById("mix").innerHTML = table(mix, [
    { t: "Event type", k: "type" }, { t: "Events", n: 1, f: (r) => bar(r.events, mixMax) },
    { t: "By bots", n: 1, f: (r) => fmt(r.bot_events) }, { t: "Repositories", n: 1, f: (r) => fmt(r.repos) }]);

  const clock = q("02_push_clock");
  const cMax = Math.max(...clock.map((r) => r.commits));
  const cell = {};
  clock.forEach((r) => (cell[`${r.weekday}-${r.hour}`] = r.commits));
  let g = "<div></div>" + [...Array(24).keys()].map((h) => `<div>${h % 3 ? "" : h}</div>`).join("");
  for (let w = 1; w <= 7; w++) {
    g += `<div>${DAYS[w]}</div>`;
    for (let h = 0; h < 24; h++) {
      const v = cell[`${w}-${h}`] || 0;
      g += `<div class="c" title="${DAYS[w]} ${h}:00 ${fmt(v)} commits" style="background:rgba(47,111,159,${(0.08 + 0.92 * v / cMax).toFixed(2)})"></div>`;
    }
  }
  document.getElementById("clock").innerHTML = `<div class="clock">${g}</div>`;

  const st = q("03_most_starred");
  document.getElementById("stars").innerHTML = table(st, [
    { t: "Repository", k: "repo" }, { t: "Stars that month", n: 1, f: (r) => bar(r.stars, st[0].stars) },
    { t: "Different people", n: 1, f: (r) => fmt(r.people) }]);

  document.getElementById("dug").innerHTML = table(q("05_dug_up"), [
    { t: "Repository", k: "repo" }, { t: "Last event before", f: (r) => esc(String(r.went_quiet).slice(0, 16).replace("T", " ")) },
    { t: "First event after", f: (r) => esc(String(r.came_back).slice(0, 16).replace("T", " ")) },
    { t: "Silent days", n: 1, f: (r) => r.silent_days.toFixed(1) }]);
  if (!q("05_dug_up").length) {
    document.getElementById("dug").innerHTML += `<p class="hint">None found. The ${fmt(l.files || 0)} hourly files read ` +
      `cover ${fmt(Math.round((l.files || 0) / 24))} days, too short for a silence of 14 days.</p>`;
  }

  const m = q("04_merge_time");
  const mMax = Math.max(...m.map((r) => r.pull_requests));
  document.getElementById("merge").innerHTML = table(m, [
    { t: "Waited", k: "waited" }, { t: "Pull requests", n: 1, f: (r) => bar(r.pull_requests, mMax) },
    { t: "Average hours", n: 1, f: (r) => r.average_hours.toFixed(1) }]);

  const w = q("06_commit_words");
  const wMax = Math.max(...w.map((r) => r.by_people + r.by_bots));
  document.getElementById("words").innerHTML = table(w, [
    { t: "First word", f: (r) => (r.first_word == null ? "(starts with no letter)" : esc(r.first_word)) }, { t: "Commits", n: 1, f: (r) => bar(r.by_people + r.by_bots, wMax) },
    { t: "Of those by bots", n: 1, f: (r) => fmt(r.by_bots) }]);

  document.getElementById("issues").innerHTML = table(q("07_issue_close_time"), [
    { t: "Repositories", k: "repositories" }, { t: "Closed issues", n: 1, f: (r) => fmt(r.closed_issues) },
    { t: "Average hours open", n: 1, f: (r) => r.average_hours.toFixed(1) },
    { t: "Closed within a day", n: 1, f: (r) => `${fmt(r.closed_within_a_day)} (${Math.round((100 * r.closed_within_a_day) / r.closed_issues)}%)` }]);

  document.getElementById("sql").textContent = (d.sql && d.sql["05_dug_up"]) || "See sql/05_dug_up.sql in the repository.";
}

fetch("report.json").then((r) => r.json()).then(render);
