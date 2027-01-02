"use strict";

// --- metadata ---------------------------------------------------------------
const SOURCES = {
  allshowtv: { name: "올쇼TV", color: "var(--c-allshowtv)", url: "https://www.allshowtv.com" },
  sharedit: { name: "쉐어드IT", color: "var(--c-sharedit)", url: "https://www.sharedit.co.kr/posts?post_type_id=4" },
  ddtube: { name: "DD튜브", color: "var(--c-ddtube)", url: "https://www.ddtube.co.kr" },
  e4ds: { name: "e4ds", color: "var(--c-e4ds)", url: "https://www.e4ds.com/webinar.asp" },
  talkit: { name: "토크아이티", color: "var(--c-talkit)", url: "https://talkit.tv/main/webinars/upcoming" },
  dubiz: { name: "두비즈", color: "var(--c-dubiz)", url: "https://dubiz.co.kr/onoffmix/" },
  cloit: { name: "CLOIT:ON", color: "var(--c-cloit)", url: "https://webinar.cloit.com" },
  chontv: { name: "채널온TV", color: "var(--c-chontv)", url: "https://chontv.com" },
  zdnet: { name: "ZDNet", color: "var(--c-zdnet)", url: "https://itsight.zdnet.co.kr/" },
  cadgraphics: { name: "캐드앤그래픽스", color: "var(--c-cadgraphics)", url: "https://www.cadgraphics.co.kr/index.php?pages=tv&sub=tv01" },
};
const SRC_HEX = {
  allshowtv: "#e8590c", sharedit: "#2f9e44", ddtube: "#1971c2", e4ds: "#9c36b5",
  talkit: "#e8478b", dubiz: "#0c8599", cloit: "#f08c00", chontv: "#6741d9",
  zdnet: "#c92a2a", cadgraphics: "#5f7a1f",
};
const PRIZES = {
  survey: { name: "설문", color: "var(--p-survey)", hex: "#1971c2" },
  question: { name: "질문", color: "var(--p-question)", hex: "#2f9e44" },
  consult: { name: "상담", color: "var(--p-consult)", hex: "#9c36b5" },
  attendance: { name: "참석/시청", color: "var(--p-attendance)", hex: "#e8590c" },
};

// 기술 종목(카테고리): 태그가 비어 있어 제목·주최 텍스트를 키워드로 분류한다.
// 순서 = 우선순위(먼저 매칭되는 종목으로 1건 배정 → 합계 = 전체 건수).
const CATEGORIES = [
  { key: "security", name: "보안", color: "var(--cat-2)",
    re: /보안|security|제로\s?트러스트|zero\s?trust|아이덴티티|identity|인증|방화벽|침해|위협|threat|취약점|vulnerab|랜섬|ransom|\bSOC\b|crowdstrike|크라우드스트라이크|배드\s?봇|bad\s?bot|OT\s?보안|사이버|cyber|복원력|resilience|디도스|ddos|악성|malware|해킹|미토스|beyondtrust|cyberark|약관|금소법/i },
  { key: "hardware", name: "반도체·하드웨어", color: "var(--cat-6)",
    re: /반도체|semicon|회로|circuit|전력|power|컨버터|converter|\bFPGA\b|임베디드|embedded|\bPCB\b|\bMCU\b|센서|sensor|\bLED\b|DC-?DC|LTspice|저잡음|신호|boot\s?sequence|인클로저|enclosure|스토리지|storage|\bHBM\b|드라이브|하드\s?드라이브|웨이퍼|\bSiC\b|MOSFET|커패시터|capacitor|계측|측정|아두이노|arduino|라즈베리|보드/i },
  { key: "factory", name: "제조·자동화·로봇", color: "var(--cat-5)",
    re: /제조|manufactur|자동화|automat|로봇|robot|팩토리|factory|\bAMR\b|모션|motion|머신비전|machine\s?vision|품질검사|산업|industr|자율제조|스마트\s?팩토리|physical\s?ai|\bMiR\b|서보|servo|공장|물류|dematic|autostore/i },
  { key: "cloud", name: "클라우드·인프라", color: "var(--cat-4)",
    re: /클라우드|cloud|\bSaaS\b|쿠버네티스|kubernetes|데이터\s?센터|datacenter|인프라|infra|마이그레이션|migrat|devops|gitlab|컨테이너|container|가상화|virtual|온프레|oracle|오라클|주권/i },
  { key: "data", name: "데이터·분석", color: "var(--cat-3)",
    re: /데이터|\bdata\b|데이터베이스|database|\bDB\b|postgres|\bSQL\b|분석|analytic|옵저버|observ|최적화|optimiz|마이닝|파이프라인|pipeline|거버넌스|governance|\bDLP\b|토큰|의사결정/i },
  { key: "network", name: "네트워크·통신", color: "var(--cat-7)",
    re: /\b5G\b|네트워크|network|통신|특화망|\bAPI\b|트래픽|traffic|\bCPO\b|광학|optic|인터커넥트|interconnect|이더넷|ethernet|무선|wireless|기지국|대역폭|번역|deepl/i },
  { key: "ai", name: "AI·에이전트", color: "var(--cat-1)",
    re: /\bAI\b|인공지능|\bLLM\b|에이전트|agent|머신러닝|machine\s?learning|딥러닝|deep\s?learning|\bGPT\b|파운데이션|foundation|온디바이스|on-?device|gemini|copilot|생성형|generative|추론|inference|엣지|edge/i },
  { key: "etc", name: "기타", color: "var(--cat-8)", re: null },
];

function classify(w) {
  const text = `${w.title || ""} ${w.host || ""} ${(w.tags || []).join(" ")}`;
  for (const c of CATEGORIES) {
    if (c.re && c.re.test(text)) return c;
  }
  return CATEGORIES[CATEGORIES.length - 1]; // 기타
}

// --- Korea time ---------------------------------------------------------------
// Every date and time on the site is Korea Standard Time (UTC+9, no daylight
// saving), whatever the viewer's own time zone is: a 14:00 KST webinar reads
// 14:00 — on the same day — from anywhere. A real instant is turned into its
// KST wall-clock fields by shifting +9 h and reading the UTC getters, which do
// not depend on the browser's zone.
const KST_MS = 9 * 60 * 60 * 1000;
const WEEKDAYS = ["일", "월", "화", "수", "목", "금", "토"];

function kst(d) { // Date → { y, m (0-based), d, h, mi, wd }
  const s = new Date(d.getTime() + KST_MS);
  return { y: s.getUTCFullYear(), m: s.getUTCMonth(), d: s.getUTCDate(),
           h: s.getUTCHours(), mi: s.getUTCMinutes(), wd: s.getUTCDay() };
}
const kstMonthOf = (d) => { const k = kst(d); return { y: k.y, m: k.m }; };

// --- state ------------------------------------------------------------------
// each menu is its own page (dashboard/, calendar/, list/); the page says which
// view it shows and where the site root is (for webinars.json / webinars.ics)
const PAGE = document.body.dataset;
const ROOT = PAGE.root || "./";

const state = {
  webinars: [],
  view: PAGE.view || "calendar",
  cursor: kstMonthOf(new Date()), // calendar month shown (KST): { y, m (0-based) }
  activeSources: new Set(Object.keys(SOURCES)),
  activePrizes: new Set(), // empty = no prize filter
  query: "", // 키워드 검색어 (제목·주최·태그·출처명)
  upcomingOnly: false, // 목록 뷰에서 지난 웨비나 숨기기
  // dashboard: month picked per card ("" = all months), kept in the URL
  periodMonth: Object.fromEntries(
    [["site", "month"], ["tech", "tech-month"]].map(([card, param]) => [card, new URLSearchParams(location.search).get(param) || ""])),
  // dashboard: sites picked per chart (empty = all), kept in the URL as
  // ?trend-sites=a,b (monthly), ?year-sites= (yearly), ?tech-sites= (기술 종목)
  // and 기술 종목 picked for the site card (?site-techs=security,ai)
  catFilter: { site: new Set((new URLSearchParams(location.search).get("site-techs") || "")
    .split(",").filter((k) => CATEGORIES.some((c) => c.key === k))) },
  siteFilter: Object.fromEntries([["month", "trend-sites"], ["year", "year-sites"], ["tech", "tech-sites"]].map(([chart, param]) =>
    [chart, new Set((new URLSearchParams(location.search).get(param) || "").split(",").filter((k) => k in SOURCES))])),
};

// --- helpers ----------------------------------------------------------------
const $ = (sel) => document.querySelector(sel);
const pad = (n) => String(n).padStart(2, "0");
const ymd = (y, m, d) => `${y}-${pad(m + 1)}-${pad(d)}`; // m is 0-based
const dayKey = (d) => { const k = kst(d); return ymd(k.y, k.m, k.d); }; // KST day of an instant

function parseDate(iso) {
  if (!iso) return null;
  const d = new Date(iso);
  return isNaN(d) ? null : d;
}

// a start stored at exactly 00:00 KST means "day known, time unknown"
const isDateOnly = (iso) => typeof iso === "string" && iso.slice(11, 19) === "00:00:00";

function fmtTime(iso) {
  const d = parseDate(iso);
  if (!d || isDateOnly(iso)) return "시간 미정";
  const k = kst(d);
  return `${pad(k.h)}:${pad(k.mi)}`;
}

function fmtDateTime(iso) {
  const d = parseDate(iso);
  if (!d) return "일정 미정";
  const k = kst(d);
  return `${k.m + 1}월 ${k.d}일 (${WEEKDAYS[k.wd]}) ${fmtTime(iso)}`;
}

function matchesQuery(w) {
  if (!state.query) return true;
  const haystack = [w.title, w.host, (w.tags || []).join(" "), SOURCES[w.source]?.name || w.source, w.source]
    .join(" ").toLocaleLowerCase();
  return haystack.includes(state.query);
}

function passesFilter(w) {
  if (!state.activeSources.has(w.source)) return false;
  if (state.activePrizes.size > 0) {
    const types = new Set((w.prizes || []).map((p) => p.type));
    let hit = false;
    for (const t of state.activePrizes) if (types.has(t)) hit = true;
    if (!hit) return false;
  }
  return matchesQuery(w);
}

function visibleWebinars() {
  return state.webinars.filter(passesFilter);
}

// --- filters UI -------------------------------------------------------------
function renderFilters() {
  const srcBox = $("#source-filters");
  srcBox.innerHTML = "";
  const allSources = Object.keys(SOURCES);
  const allOn = state.activeSources.size === allSources.length;
  const allChip = document.createElement("button");
  allChip.type = "button";
  allChip.className = "chip all-chip" + (allOn ? " active" : "");
  allChip.textContent = "전체";
  if (allOn) allChip.style.background = "var(--accent)";
  allChip.setAttribute("aria-pressed", allOn ? "true" : "false");
  allChip.title = "모든 출처 보기";
  allChip.onclick = () => {
    for (const key of allSources) state.activeSources.add(key);
    render();
  };
  srcBox.appendChild(allChip);
  for (const [key, meta] of Object.entries(SOURCES)) {
    const chip = document.createElement("button");
    const on = state.activeSources.has(key);
    chip.className = "chip" + (on ? " active" : " off");
    chip.style.background = on ? SRC_HEX[key] : "";
    chip.setAttribute("aria-pressed", on ? "true" : "false");
    chip.innerHTML = `<span class="dot"></span>${meta.name}`;
    chip.onclick = () => {
      if (state.activeSources.has(key)) state.activeSources.delete(key);
      else state.activeSources.add(key);
      render();
    };
    srcBox.appendChild(chip);
  }

  const prizeBox = $("#prize-filters");
  prizeBox.innerHTML = "";
  const label = document.createElement("span");
  label.className = "chip";
  label.style.cursor = "default";
  label.style.borderStyle = "dashed";
  label.textContent = "🎁 경품";
  prizeBox.appendChild(label);
  for (const [key, meta] of Object.entries(PRIZES)) {
    const chip = document.createElement("button");
    const on = state.activePrizes.has(key);
    chip.className = "chip" + (on ? " active" : "");
    chip.style.background = on ? meta.hex : "";
    chip.textContent = meta.name;
    chip.onclick = () => {
      if (state.activePrizes.has(key)) state.activePrizes.delete(key);
      else state.activePrizes.add(key);
      render();
    };
    prizeBox.appendChild(chip);
  }
}

// --- calendar ---------------------------------------------------------------
function renderCalendar() {
  const grid = $("#calendar-grid");
  grid.innerHTML = "";
  const { y, m } = state.cursor;
  $("#cal-title").textContent = `${y}년 ${m + 1}월`;

  const byDay = {};
  for (const w of visibleWebinars()) {
    const d = parseDate(w.start_kst);
    if (!d) continue;
    (byDay[dayKey(d)] = byDay[dayKey(d)] || []).push(w);
  }

  // pure calendar arithmetic in UTC: independent of the viewer's zone
  const startPad = new Date(Date.UTC(y, m, 1)).getUTCDay();
  const daysInMonth = new Date(Date.UTC(y, m + 1, 0)).getUTCDate();
  const todayKey = dayKey(new Date());

  for (let i = 0; i < startPad; i++) {
    const cell = document.createElement("div");
    cell.className = "cal-cell empty";
    grid.appendChild(cell);
  }

  for (let day = 1; day <= daysInMonth; day++) {
    const weekday = (startPad + day - 1) % 7;
    const k = ymd(y, m, day);
    const cell = document.createElement("div");
    cell.className = "cal-cell";
    if (weekday === 0) cell.classList.add("sun");
    if (weekday === 6) cell.classList.add("sat");
    if (k === todayKey) cell.classList.add("today");

    const num = document.createElement("div");
    num.className = "daynum";
    num.textContent = day;
    cell.appendChild(num);

    const events = (byDay[k] || []).sort((a, b) =>
      (a.start_kst || "").localeCompare(b.start_kst || "")
    );
    for (const w of events) {
      const ev = document.createElement("div");
      ev.className = "ev";
      ev.style.background = SRC_HEX[w.source] || "#666";
      const gift = (w.prizes && w.prizes.length) ? '<span class="gift">🎁</span>' : "";
      ev.innerHTML = `${gift}<span class="ev-title">${isDateOnly(w.start_kst) ? "" : fmtTime(w.start_kst) + " "}${escapeHtml(w.title)}</span>`;
      ev.title = w.title;
      ev.onclick = () => openModal(w);
      cell.appendChild(ev);
    }
    grid.appendChild(cell);
  }
}

// --- list -------------------------------------------------------------------
function renderList() {
  const box = $("#list-view");
  box.innerHTML = "";
  const all = visibleWebinars().filter((w) => w.start_kst);
  const todayKey = dayKey(new Date());
  const upcomingCount = all.filter((w) => dayKey(parseDate(w.start_kst)) >= todayKey).length;
  const pastCount = all.length - upcomingCount;

  // 목록 상단 도구모음: 예정/지난 건수 + 지난 웨비나 숨기기 토글
  const toolbar = document.createElement("div");
  toolbar.className = "list-toolbar";
  const summary = document.createElement("span");
  summary.className = "list-summary";
  summary.textContent = `예정 ${upcomingCount}개 · 지난 ${pastCount}개`;
  toolbar.appendChild(summary);
  if (pastCount > 0) {
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = "list-toggle" + (state.upcomingOnly ? " active" : "");
    toggle.setAttribute("aria-pressed", state.upcomingOnly ? "true" : "false");
    toggle.textContent = state.upcomingOnly ? "지난 웨비나 보기" : "지난 웨비나 숨기기";
    toggle.onclick = () => { state.upcomingOnly = !state.upcomingOnly; render(); };
    toolbar.appendChild(toggle);
  }
  box.appendChild(toolbar);

  const items = (state.upcomingOnly ? all.filter((w) => dayKey(parseDate(w.start_kst)) >= todayKey) : all)
    .sort((a, b) => a.start_kst.localeCompare(b.start_kst));

  const groups = {};
  for (const w of items) {
    const d = parseDate(w.start_kst);
    const k = dayKey(d);
    (groups[k] = groups[k] || []).push(w);
  }

  let anchored = false;
  for (const k of Object.keys(groups).sort()) {
    const wrap = document.createElement("div");
    wrap.className = "list-day";
    // mark the first group on/after today so we can auto-scroll there
    const isAnchor = !anchored && k >= todayKey;
    if (isAnchor) {
      wrap.id = "list-today-anchor";
      wrap.classList.add("is-today");
      anchored = true;
    }
    const isToday = k === todayKey;
    if (isToday) wrap.classList.add("today-group");  // highlight today's webinars
    const kd = kst(parseDate(groups[k][0].start_kst));
    const h = document.createElement("h3");
    h.textContent = `${kd.y}. ${kd.m + 1}. ${kd.d} (${WEEKDAYS[kd.wd]})`;
    if (isToday) h.innerHTML = escapeHtml(h.textContent) + ' <span class="today-badge">오늘</span>';
    wrap.appendChild(h);

    for (const w of groups[k]) {
      const card = document.createElement("div");
      card.className = "list-card";
      card.onclick = () => openModal(w);
      const cat = classify(w);
      const prizeBadges = (w.prizes || [])
        .map((p) => `<span class="badge" style="background:${PRIZES[p.type]?.hex || '#888'}">🎁 ${PRIZES[p.type]?.name || p.type}</span>`)
        .join("");
      card.innerHTML = `
        <div class="src-bar" style="background:${SRC_HEX[w.source] || '#666'}"></div>
        <div class="lc-body">
          <p class="lc-title">${escapeHtml(w.title)}</p>
          <div class="lc-meta">
            <span>🕒 ${fmtTime(w.start_kst)}</span>
            <span class="src-tag" style="background:${SRC_HEX[w.source] || '#666'}">${SOURCES[w.source]?.name || w.source}</span>
            <span class="cat-tag" style="background:${cat.color}">${escapeHtml(cat.name)}</span>
            ${w.host ? `<span>${escapeHtml(w.host)}</span>` : ""}
          </div>
          ${prizeBadges ? `<div class="lc-prizes">${prizeBadges}</div>` : ""}
        </div>`;
      wrap.appendChild(card);
    }
    box.appendChild(wrap);
  }
  if (!items.length) {
    box.insertAdjacentHTML("beforeend", `<p class="empty">${state.query ? "검색어와 일치하는 웨비나가 없습니다." : (state.upcomingOnly ? "예정된 웨비나가 없습니다." : "표시할 웨비나가 없습니다.")}</p>`);
  }
}

// --- dashboard --------------------------------------------------------------
function monthKey(iso) { const d = parseDate(iso); if (!d) return null; const k = kst(d); return `${k.y}-${pad(k.m + 1)}`; }

// horizontal bar chart: rows = [{name, value, color}] (label carries identity,
// value is direct-labeled — satisfies the light-mode contrast relief rule)
function hbars(rows) {
  const max = Math.max(1, ...rows.map((r) => r.value));
  return `<div class="hbars">${rows.map((r) => `
    <div class="hbar-row" title="${escapeHtml(r.name)}: ${r.value}건">
      <span class="hbar-name"><span class="hbar-dot" style="background:${r.color}"></span>${escapeHtml(r.name)}</span>
      <span class="hbar-track"><span class="hbar-fill" style="width:${(r.value / max) * 100}%;background:${r.color}${r.value ? "" : ";min-width:0"}"></span></span>
      <span class="hbar-val" style="color:${r.color}">${r.value}</span>
    </div>`).join("")}</div>`;
}

// stacking order of the per-site monthly columns (bottom → top): the order whose
// neighbouring site colors stay most distinct under color-vision deficiency
const STACK_ORDER = ["ddtube", "sharedit", "e4ds", "zdnet", "chontv", "allshowtv", "dubiz", "cloit", "talkit", "cadgraphics"];

// dark or white ink, whichever reads better on a segment's fill color
function inkOn(hex) {
  const lin = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  const lum = (h) => {
    const [r, g, b] = [1, 3, 5].map((i) => lin(parseInt(h.slice(i, i + 2), 16) / 255));
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const L = lum(hex), dark = "#1a2233";
  return (L + 0.05) / (lum(dark) + 0.05) > 1.05 / (L + 0.05) ? dark : "#ffffff";
}

// stacked column chart: cols = [{label, value, current, parts: [{key, value}]}]
// one segment per site (site color), total on top, per-site counts inside
// segments tall enough to hold them, and the full breakdown in each tooltip
function stackedVbars(cols, trackPx) {
  const max = Math.max(1, ...cols.map((c) => c.value));
  const shown = STACK_ORDER.filter((k) => cols.some((c) => c.parts.some((p) => p.key === k && p.value)));
  const legend = `<div class="chart-legend">${shown.map((k) => `
    <span class="legend-item"><span class="hbar-dot" style="background:${SRC_HEX[k]}"></span>${escapeHtml(SOURCES[k]?.name || k)}</span>`).join("")}</div>`;
  const bars = cols.map((c, i) => {
    const parts = STACK_ORDER.map((k) => c.parts.find((p) => p.key === k)).filter((p) => p && p.value);
    const segs = parts.map((p) => {
      const name = SOURCES[p.key]?.name || p.key;
      // a lone segment's count is already the total above the bar
      const label = parts.length > 1 && (p.value / max) * trackPx >= 14 ? p.value : "";
      return `<span class="vseg" style="flex-grow:${p.value};background:${SRC_HEX[p.key]};color:${inkOn(SRC_HEX[p.key])}" aria-label="${escapeHtml(name)} ${p.value}건">${label}</span>`;
    }).join("");
    const tip = parts.length ? `
        <span class="vbar-tip" role="tooltip"><b>${escapeHtml(c.label)} · ${c.value}건</b>${parts.slice().reverse().map((p) => `
          <span class="tip-row"><span class="hbar-dot" style="background:${SRC_HEX[p.key]}"></span>${escapeHtml(SOURCES[p.key]?.name || p.key)}<b>${p.value}</b></span>`).join("")}</span>` : "";
    return `
    <div class="vbar-col${c.current ? " is-current" : ""}${i >= cols.length / 2 ? " tip-left" : ""}" tabindex="0" aria-label="${escapeHtml(c.label)}: ${c.value}건${parts.map((p) => `, ${escapeHtml(SOURCES[p.key]?.name || p.key)} ${p.value}건`).join("")}">
      <span class="vbar-track"><span class="vbar-fill vbar-stack" style="height:${(c.value / max) * 100}%">
        <span class="vbar-val">${c.value}</span>${segs}</span></span>
      <span class="vbar-label">${escapeHtml(c.label)}</span>${tip}
    </div>`;
  }).join("");
  // table view: the same numbers for readers who can't hover or tell colors apart
  const table = `
    <details class="chart-table"><summary>표로 보기</summary>
      <div class="table-scroll"><table>
        <thead><tr><th>사이트</th>${cols.map((c) => `<th>${escapeHtml(c.label)}</th>`).join("")}</tr></thead>
        <tbody>${shown.slice().reverse().map((k) => `<tr><th><span class="hbar-dot" style="background:${SRC_HEX[k]}"></span>${escapeHtml(SOURCES[k]?.name || k)}</th>${cols.map((c) => {
          const v = c.parts.find((p) => p.key === k)?.value || 0;
          return `<td>${v || "·"}</td>`;
        }).join("")}</tr>`).join("")}
          <tr class="total"><th>합계</th>${cols.map((c) => `<td>${c.value}</td>`).join("")}</tr></tbody>
      </table></div>
    </details>`;
  return `${legend}<div class="vbars vbars-stacked" style="height:${trackPx + 40}px">${bars}</div>${table}`;
}

function renderDashboard() {
  const box = $("#dashboard-view");
  const all = state.webinars;
  if (!all.length) { box.innerHTML = '<p class="empty">표시할 데이터가 없습니다.</p>'; return; }

  const now = kst(new Date()); // today in Korea
  const todayKey = ymd(now.y, now.m, now.d);
  const thisMonth = `${now.y}-${pad(now.m + 1)}`;
  const upcoming = all.filter((w) => (w.start_kst || "") && dayKey(parseDate(w.start_kst) || new Date(0)) >= todayKey);
  const activeSites = new Set(all.map((w) => w.source));
  const thisMonthCount = all.filter((w) => monthKey(w.start_kst) === thisMonth).length;

  // the period cards count webinars of the whole period or of one month
  const inMonth = (month) => (month ? all.filter((w) => monthKey(w.start_kst) === month) : all);

  // per-source counts (identity color = each site's brand color)
  const siteRowsFor = (month, _sites, cats) => {
    const bySite = {};
    for (const w of inMonth(month)) {
      if (cats?.size && !cats.has(classify(w).key)) continue;
      bySite[w.source] = (bySite[w.source] || 0) + 1;
    }
    return Object.keys(SOURCES)
      .map((k) => ({ name: SOURCES[k].name, value: bySite[k] || 0, color: SRC_HEX[k] }))
      .sort((a, b) => b.value - a.value);
  };

  // per-category counts (기술 종목), optionally only for some sites
  const catRowsFor = (month, sites) => {
    const byCat = new Map(CATEGORIES.map((c) => [c.key, 0]));
    for (const w of inMonth(month)) {
      if (sites?.size && !sites.has(w.source)) continue;
      const c = classify(w);
      byCat.set(c.key, byCat.get(c.key) + 1);
    }
    return CATEGORIES
      .map((c) => ({ name: c.name, value: byCat.get(c.key), color: c.color }))
      .filter((r) => r.value > 0)
      .sort((a, b) => b.value - a.value);
  };

  const PERIOD_CARDS = {
    site: { param: "month", cats: true, rowsFor: siteRowsFor, allSub: "출처별 수집 건수 (전체 기간)" },
    tech: { param: "tech-month", sites: true, rowsFor: catRowsFor, allSub: "제목 키워드 기반 자동 분류 · 기술 트렌드 (전체 기간)" },
  };
  const periodSub = (card, month, sites, cats) => {
    if (!month && !sites?.size && !cats?.size) return PERIOD_CARDS[card].allSub;
    const n = inMonth(month).filter((w) =>
      (!sites?.size || sites.has(w.source)) && (!cats?.size || cats.has(classify(w).key))).length;
    return [
      month ? `${month.replace("-", "년 ")}월 개최 기준` : "전체 기간",
      sites?.size ? [...sites].map((k) => SOURCES[k].name).join(", ") : "",
      cats?.size ? CATEGORIES.filter((c) => cats.has(c.key)).map((c) => c.name).join(", ") : "",
      `${n}건`,
    ].filter(Boolean).join(" · ");
  };
  // a card whose bars can be shown for 전체 or one month (chips above the bars),
  // and narrowed by a second chip row: sites (기술 종목 card) or 기술 종목 (site card)
  const periodCard = (card, title) => `
      <div class="card" data-period="${card}">
        <h3>${title}</h3>
        <p class="card-sub period-sub"></p>
        <div class="month-chips period-chips" role="group" aria-label="${title} 기간 선택">
          <button type="button" data-month="">전체</button>${monthCols.map((c) => `
          <button type="button" data-month="${c.key}"${c.current ? ' class="is-current" title="이번 달"' : ""}>${escapeHtml(c.label)}</button>`).join("")}
        </div>${PERIOD_CARDS[card].sites ? siteChipsHtml(title) : ""}${PERIOD_CARDS[card].cats ? catChipsHtml(title) : ""}
        <div class="period-bars"></div>
      </div>`;

  // monthly trend: fill every month between the first and last dated webinar
  const months = all.map((w) => monthKey(w.start_kst)).filter(Boolean).sort();
  let monthCols = [];
  if (months.length) {
    const [ys, ms] = months[0].split("-").map(Number);
    const [ye, me] = months[months.length - 1].split("-").map(Number);
    const counts = {};
    const bySiteMonth = {};
    for (const w of all) {
      const m = monthKey(w.start_kst);
      if (!m) continue;
      counts[m] = (counts[m] || 0) + 1;
      bySiteMonth[m] = bySiteMonth[m] || {};
      bySiteMonth[m][w.source] = (bySiteMonth[m][w.source] || 0) + 1;
    }
    for (let y = ys, m = ms; y < ye || (y === ye && m <= me); m === 12 ? (y++, m = 1) : m++) {
      const key = `${y}-${pad(m)}`;
      const parts = Object.entries(bySiteMonth[key] || {}).map(([k, v]) => ({ key: k, value: v }));
      monthCols.push({ key, label: `${String(y).slice(2)}.${pad(m)}`, value: counts[key] || 0, current: key === thisMonth, parts });
    }
  }

  // yearly totals, by site
  const byYear = {};
  for (const w of all) {
    const y = (w.start_kst || "").slice(0, 4);
    if (!y) continue;
    byYear[y] = byYear[y] || {};
    byYear[y][w.source] = (byYear[y][w.source] || 0) + 1;
  }
  const yearCols = Object.keys(byYear).sort().map((y) => {
    const parts = Object.entries(byYear[y]).map(([k, v]) => ({ key: k, value: v }));
    return { label: `${y}년`, value: parts.reduce((n, p) => n + p.value, 0), current: y === String(now.y), parts };
  });

  const STACK_CARDS = {
    month: { param: "trend-sites", cols: monthCols, basis: "개최월 기준 건수", hint: "강조 = 이번 달" },
    year: { param: "year-sites", cols: yearCols, basis: "개최연도 기준 건수", hint: "강조 = 올해" },
  };
  // a stacked-by-site column chart with site chips to filter it
  const stackCard = (chart, title) => `
      <div class="card span-2" data-stack="${chart}">
        <h3>${title}</h3>
        <p class="card-sub stack-sub"></p>${siteChipsHtml(title)}
        <div class="stack-body"></div>
      </div>`;

  box.innerHTML = `
    <div class="dash-kpis">
      <div class="kpi"><span class="kpi-val">${all.length}</span><span class="kpi-label">전체 웨비나</span><span class="kpi-sub">수집 누적</span></div>
      <div class="kpi"><span class="kpi-val">${upcoming.length}</span><span class="kpi-label">예정 웨비나</span><span class="kpi-sub">오늘 이후</span></div>
      <div class="kpi"><span class="kpi-val">${activeSites.size}<span style="font-size:1rem;color:var(--text-muted)"> / ${Object.keys(SOURCES).length}</span></span><span class="kpi-label">수집 사이트</span><span class="kpi-sub">일정 등록됨</span></div>
      <div class="kpi"><span class="kpi-val">${thisMonthCount}</span><span class="kpi-label">이번 달 웨비나</span><span class="kpi-sub">${thisMonth}</span></div>
    </div>

    <div class="dash-grid">
${periodCard("site", "사이트별 웨비나 수")}${periodCard("tech", "기술 종목 분포")}
${stackCard("month", "월별 웨비나 추이")}${stackCard("year", "연도별 웨비나 수")}
    </div>
    <p class="dash-note">※ 기술 종목은 웨비나 제목·주최명 키워드로 자동 분류한 추정치이며, 실제 주제와 다를 수 있습니다.</p>`;

  // month chips: redraw only that card's bars, and keep the choice in the URL
  box.querySelectorAll("[data-period]").forEach((el) => {
    const card = el.dataset.period;
    const { param, rowsFor } = PERIOD_CARDS[card];
    const siteRow = el.querySelector(".site-chips");
    const catRow = el.querySelector(".cat-chips");
    const sites = siteRow ? state.siteFilter[card] : null;
    const cats = catRow ? state.catFilter[card] : null;
    const chips = el.querySelectorAll(".period-chips button");
    const draw = () => {
      const month = state.periodMonth[card];
      chips.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.month === month)));
      el.querySelector(".period-sub").textContent = periodSub(card, month, sites, cats);
      const rows = rowsFor(month, sites, cats);
      el.querySelector(".period-bars").innerHTML = rows.length ? hbars(rows) : '<p class="empty">해당 웨비나가 없습니다.</p>';
      setParam(param, month);
      if (sites) setParam(PERIOD_SITE_PARAM[card], [...sites].join(","));
      if (cats) setParam(PERIOD_CAT_PARAM[card], [...cats].join(","));
    };
    chips.forEach((b) => (b.onclick = () => { state.periodMonth[card] = b.dataset.month; draw(); }));
    if (siteRow) bindToggleChips(siteRow, sites, Object.keys(SOURCES).length, draw);
    if (catRow) bindToggleChips(catRow, cats, CATEGORIES.length, draw);
    if (!monthCols.some((c) => c.key === state.periodMonth[card])) state.periodMonth[card] = "";
    draw();
    revealPressed(el.querySelector(".period-chips"));
    revealPressed(siteRow);
    revealPressed(catRow);
  });

  // monthly / yearly charts: site chips pick which sites are stacked; the scale
  // follows the selection so a small site stays readable, colors stay per site
  box.querySelectorAll("[data-stack]").forEach((el) => {
    const chart = el.dataset.stack;
    const { param, cols: allCols, basis, hint } = STACK_CARDS[chart];
    const on = state.siteFilter[chart]; // empty = all sites
    const draw = () => {
      const cols = allCols.map((c) => {
        const parts = c.parts.filter((p) => !on.size || on.has(p.key));
        return { ...c, parts, value: parts.reduce((n, p) => n + p.value, 0) };
      });
      const total = cols.reduce((n, c) => n + c.value, 0);
      el.querySelector(".stack-sub").textContent = on.size
        ? `${basis} · ${[...on].map((k) => SOURCES[k].name).join(", ")} · ${total}건 (${hint})`
        : `${basis} · 색 = 사이트, 막대 위 숫자 = 합계 (${hint})`;
      el.querySelector(".stack-body").innerHTML = stackedVbars(cols, 220);
      setParam(param, [...on].join(","));
    };
    bindToggleChips(el.querySelector(".site-chips"), on, Object.keys(SOURCES).length, draw);
    draw();
    revealPressed(el.querySelector(".site-chips"));
  });
}

const PERIOD_SITE_PARAM = { tech: "tech-sites" };
const PERIOD_CAT_PARAM = { site: "site-techs" };

// update one dashboard query parameter in place ("" removes it; commas stay readable)
function setParam(name, value) {
  const url = new URL(location.href);
  if (value) url.searchParams.set(name, value); else url.searchParams.delete(name);
  history.replaceState(null, "", url.href.replace(/%2C/gi, ","));
}

// a row of toggle chips: 전체 + one per item (key, name, dot color)
function toggleChipsHtml(cls, label, items) {
  return `
        <div class="month-chips toggle-chips ${cls}" role="group" aria-label="${label}">
          <button type="button" data-key="">전체</button>${items.map((it) => `
          <button type="button" data-key="${it.key}"><span class="hbar-dot" style="background:${it.color}"></span>${escapeHtml(it.name)}</button>`).join("")}
        </div>`;
}

// site chips: one per site (site color dot)
function siteChipsHtml(title) {
  return toggleChipsHtml("site-chips", `${title} 사이트 선택`,
    Object.keys(SOURCES).map((k) => ({ key: k, name: SOURCES[k].name, color: SRC_HEX[k] })));
}

// 기술 종목 chips: one per category (category color dot)
function catChipsHtml(title) {
  return toggleChipsHtml("cat-chips", `${title} 기술 종목 선택`, CATEGORIES);
}

// picking a chip toggles its key in `picked` (a Set, empty = all); 전체 — or
// every item picked (`total`) — clears it. Calls onChange after each click.
function bindToggleChips(row, picked, total, onChange) {
  const chips = row.querySelectorAll("button");
  const sync = () => {
    row.toggleAttribute("data-filtered", picked.size > 0);
    chips.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.key ? picked.has(b.dataset.key) : !picked.size)));
  };
  chips.forEach((b) => (b.onclick = () => {
    const k = b.dataset.key;
    if (!k) picked.clear();
    else if (picked.has(k)) picked.delete(k);
    else picked.add(k);
    if (picked.size === total) picked.clear();
    sync();
    onChange();
  }));
  sync();
}

// a chip row scrolls sideways on phones: on load, bring the first picked chip
// (from the URL) into view instead of leaving it off-screen
function revealPressed(row) {
  const chip = row && [...row.querySelectorAll('[aria-pressed="true"]')].find((b) => b !== row.firstElementChild);
  if (chip && row.scrollWidth > row.clientWidth) row.scrollLeft = chip.offsetLeft - row.offsetLeft - 8;
}

// --- modal ------------------------------------------------------------------
function gcalLink(w) {
  const s = parseDate(w.start_kst);
  if (!s) return null;
  const e = parseDate(w.end_kst) || new Date(s.getTime() + 3600000);
  const fmt = (d) =>
    d.getUTCFullYear() + pad(d.getUTCMonth() + 1) + pad(d.getUTCDate()) + "T" +
    pad(d.getUTCHours()) + pad(d.getUTCMinutes()) + "00Z";
  const details = [
    w.host ? `주최: ${w.host}` : "",
    `신청: ${w.register_url || w.url}`,
  ].filter(Boolean).join("\n");
  // date-only (unknown time) -> all-day: YYYYMMDD/YYYYMMDD(next day), taken
  // from the KST date string so the viewer's own timezone can't shift the day
  let dates = `${fmt(s)}/${fmt(e)}`;
  if (isDateOnly(w.start_kst)) {
    const day = w.start_kst.slice(0, 10);
    const next = new Date(`${day}T12:00:00Z`);
    next.setUTCDate(next.getUTCDate() + 1);
    dates = `${day.replace(/-/g, "")}/${next.toISOString().slice(0, 10).replace(/-/g, "")}`;
  }
  const p = new URLSearchParams({
    action: "TEMPLATE",
    text: `[웨비나] ${w.title}`,
    dates,
    details,
    ctz: "Asia/Seoul",
  });
  return `https://calendar.google.com/calendar/render?${p.toString()}`;
}

function icsEscape(value) {
  return String(value || "")
    .replace(/\\/g, "\\\\")
    .replace(/;/g, "\\;")
    .replace(/,/g, "\\,")
    .replace(/\r?\n/g, "\\n");
}

// 이 웨비나 하나만 구글 캘린더/아이폰 캘린더에 넣을 수 있도록 최소 ICS 파일을 만든다.
function icsForWebinar(w) {
  const s = parseDate(w.start_kst);
  if (!s) return null;
  const e = parseDate(w.end_kst) || new Date(s.getTime() + 3600000);
  const fmtUtc = (d) => d.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}Z$/, "Z");
  let dtStart = `DTSTART:${fmtUtc(s)}`;
  let dtEnd = `DTEND:${fmtUtc(e)}`;
  if (isDateOnly(w.start_kst)) {
    const day = w.start_kst.slice(0, 10).replace(/-/g, "");
    const next = new Date(`${w.start_kst.slice(0, 10)}T12:00:00Z`);
    next.setUTCDate(next.getUTCDate() + 1);
    dtStart = `DTSTART;VALUE=DATE:${day}`;
    dtEnd = `DTEND;VALUE=DATE:${next.toISOString().slice(0, 10).replace(/-/g, "")}`;
  }
  const desc = [
    w.host ? `주최: ${w.host}` : "",
    `신청: ${w.register_url || w.url || ""}`,
  ].filter(Boolean).join("\n");
  return [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//webinar hub//KO",
    "CALSCALE:GREGORIAN",
    "BEGIN:VEVENT",
    `UID:${icsEscape(w.id || "webinar")}@webinar-hub`,
    `DTSTAMP:${fmtUtc(new Date())}`,
    dtStart,
    dtEnd,
    `SUMMARY:${icsEscape(`[웨비나] ${w.title}`)}`,
    `DESCRIPTION:${icsEscape(desc)}`,
    w.url ? `URL:${w.url}` : "",
    "END:VEVENT",
    "END:VCALENDAR",
  ].filter(Boolean).join("\r\n") + "\r\n";
}

function downloadWebinarIcs(w) {
  const ics = icsForWebinar(w);
  if (!ics) return;
  const blob = new Blob([ics], { type: "text/calendar;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `webinar-${w.id || "event"}.ics`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function openModal(w) {
  const body = $("#modal-body");
  // 경품 섹션: 텍스트 경품(배지) + 경품 안내 이미지(배너)를 함께 표시, 없으면 안내.
  const prizeItems = (w.prizes || []).map((p) => `
        <div class="prize-item">
          <div class="p-head"><span class="badge" style="background:${PRIZES[p.type]?.hex || '#888'}">${PRIZES[p.type]?.name || p.type}</span>${p.item ? `<strong>${escapeHtml(p.item)}</strong>` : ""}</div>
          ${p.condition ? `<div class="p-cond">${escapeHtml(p.condition)}</div>` : ""}
        </div>`).join("");
  const prizeImgs = (w.prize_images || [])
    .map((src) => `<img class="prize-img" src="${escapeHtml(encodeURI(src))}" alt="${escapeHtml(w.title)} 경품 안내" loading="lazy">`)
    .join("");
  const prizeInner = prizeItems || prizeImgs
    ? prizeItems + prizeImgs
    : `<div class="prize-empty">경품 안내는 주최 측이 <b>홍보 이미지</b>로만 제공하는 경우가 많습니다. ${w.thumbnail ? "위 <b>홍보 배너</b> 또는 " : ""}아래 <b>사이트에서 신청</b>에서 설문·시청·상담 경품(예: 스타벅스 쿠폰·태블릿 등)을 확인하세요.</div>`;
  const prizeHtml = `<div class="modal-prizes"><h4>🎁 경품 정보</h4>${prizeInner}</div>`;

  const gcal = gcalLink(w);
  const hasIcs = !!icsForWebinar(w);
  body.innerHTML = `
    <div class="modal-body">
      <h3>${escapeHtml(w.title)}</h3>
      ${w.thumbnail ? `<img class="modal-thumb" src="${escapeHtml(encodeURI(w.thumbnail))}" alt="${escapeHtml(w.title)} 홍보 이미지" loading="lazy">` : ""}
      <div class="modal-row"><span class="k">출처</span><span><span class="src-tag" style="background:${SRC_HEX[w.source] || '#666'}">${SOURCES[w.source]?.name || w.source}</span></span></div>
      <div class="modal-row"><span class="k">일시</span><span>${fmtDateTime(w.start_kst)}</span></div>
      ${w.host ? `<div class="modal-row"><span class="k">주최</span><span>${escapeHtml(w.host)}</span></div>` : ""}
      ${w.registered ? `<div class="modal-row"><span class="k">상태</span><span>✅ 자동 등록됨</span></div>` : ""}
      ${prizeHtml}
      <div class="modal-actions">
        <a class="btn primary" href="${escapeHtml(w.register_url || w.url || "#")}" target="_blank" rel="noopener">사이트에서 신청 ↗</a>
        ${gcal ? `<a class="btn" href="${escapeHtml(gcal)}" target="_blank" rel="noopener">📅 구글 캘린더 추가</a>` : ""}
        ${hasIcs ? `<button class="btn" type="button" id="modal-ics">📥 이 일정 ICS로 저장</button>` : ""}
      </div>
    </div>`;
  const icsBtn = $("#modal-ics");
  if (icsBtn) icsBtn.onclick = () => downloadWebinarIcs(w);
  openModal.lastFocus = document.activeElement;
  $("#modal").classList.remove("hidden");
  const closeBtn = $("#modal .modal-close");
  if (closeBtn) closeBtn.focus();
}

function closeModal() {
  const modal = $("#modal");
  if (!modal || modal.classList.contains("hidden")) return;
  modal.classList.add("hidden");
  if (openModal.lastFocus && typeof openModal.lastFocus.focus === "function") openModal.lastFocus.focus();
}

// --- ICS subscription help --------------------------------------------------
function openIcsHelp() {
  const icsUrl = new URL(`${ROOT}webinars.ics`, location.href).href;
  const body = $("#modal-body");
  body.innerHTML = `
    <div class="modal-body ics-help">
      <h3>📅 구글 캘린더에 웨비나 일정 구독하기</h3>
      <p class="ics-help-intro">아래 ICS 주소를 구글 캘린더에 <b>URL로 추가</b>하면, 이 사이트의 웨비나 일정이 <b>자동으로 구독</b>되어 매일 갱신됩니다. 로그인·설치 없이 무료로 이용할 수 있어요.</p>
      <div class="ics-url-box">
        <code id="ics-url">${escapeHtml(icsUrl)}</code>
        <button class="btn" id="ics-copy" type="button">복사</button>
      </div>
      <ol class="ics-steps">
        <li>웹브라우저(PC 권장)에서 <a href="https://calendar.google.com/" target="_blank" rel="noopener">구글 캘린더</a>를 엽니다.</li>
        <li>왼쪽 <b>"다른 캘린더"</b> 옆의 <b>+</b> 버튼을 클릭한 뒤 <b>"URL로 추가"</b>를 선택합니다.</li>
        <li>위 ICS 주소를 붙여넣고 <b>"캘린더 추가"</b>를 클릭합니다.</li>
        <li>완료! "다른 캘린더" 목록에 <b>웨비나 일정</b>이 추가되며, 이후 자동으로 갱신됩니다.</li>
      </ol>
      <p class="ics-help-note">⏱️ 구글의 외부 URL 캘린더 새로고침은 다소 느릴 수 있습니다(보통 몇 시간~하루). 스마트폰 앱에서는 PC/웹에서 구독한 캘린더가 <b>설정 → 캘린더 표시</b>에 켜져 있어야 보입니다.</p>
    </div>`;
  $("#modal").classList.remove("hidden");
  const copyBtn = $("#ics-copy");
  if (copyBtn) {
    copyBtn.onclick = () => {
      const done = () => {
        copyBtn.textContent = "복사됨 ✓";
        setTimeout(() => (copyBtn.textContent = "복사"), 1500);
      };
      if (navigator.clipboard?.writeText) {
        navigator.clipboard.writeText(icsUrl).then(done).catch(() => {});
      }
    };
  }
}

// Data coverage and date certainty: derived from the same filtered JSON as each view.
// The date-only bucket is separate from missing/invalid dates, not a confirmed midnight start.
function renderScheduleOverview() {
  const view = document.querySelector('#' + state.view + '-view');
  if (!view) return;
  let box = document.getElementById('schedule-overview');
  if (!box) {
    box = document.createElement('section');
    box.id = 'schedule-overview';
    box.className = 'schedule-overview';
    view.parentNode.insertBefore(box, view);
  }
  let records = state.view === 'dashboard' ? state.webinars : visibleWebinars();
  if (state.view === 'calendar') {
    records = records.filter(w => monthKey(w.start_kst) === state.cursor.y + '-' + pad(state.cursor.m + 1));
  }
  if (state.view === 'list' && state.upcomingOnly) {
    const today = dayKey(new Date());
    records = records.filter(w => parseDate(w.start_kst) && dayKey(parseDate(w.start_kst)) >= today);
  }
  const rows = [
    {name: '시간 표시', n: records.filter(w => parseDate(w.start_kst) && !isDateOnly(w.start_kst)).length},
    {name: '날짜만 표시', n: records.filter(w => parseDate(w.start_kst) && isDateOnly(w.start_kst)).length},
    {name: '일정 미정', n: records.filter(w => !parseDate(w.start_kst)).length}
  ];
  const scope = state.view === 'dashboard' ? '전체 수집 기록' : state.view === 'calendar' ? '선택 월 · 현재 필터' : '현재 목록 조건';
  box.innerHTML = '<h2>일정 확인 한눈에 보기</h2><p class="schedule-scope">' + scope + ' · ' + records.length + '건</p>' +
    '<div class="schedule-buckets">' + rows.map((row,i) => '<div class="schedule-bucket"><span>' + row.name +
      '</span><strong>' + row.n + '건</strong><div class="schedule-track" aria-hidden="true"><span class="bucket-' + i +
      '" style="width:' + (records.length ? row.n / records.length * 100 : 0) + '%"></span></div></div>').join('') +
    '</div><ol class="schedule-flow"><li>일정 찾기</li><li>주최 원문에서 일시·참가 조건 확인</li><li>필요 시 캘린더에 추가</li></ol>' +
    '<p class="schedule-source">근거: <a href="' + ROOT + 'webinars.json">수집 데이터 (JSON)</a> · 날짜만 제공된 일정은 시간 미정으로 별도 집계합니다. 실제 일정과 경품은 각 주최 사이트에서 다시 확인하세요.</p>';
}

// --- render orchestration ---------------------------------------------------
function render() {
  // the dashboard is a whole-dataset overview: its page has no source/prize filters
  renderScheduleOverview();
  if (state.view === "dashboard") { renderDashboard(); renderTimingPanel(); return; }
  renderFilters();
  if (state.view === "calendar") renderCalendar();
  else renderList();

  // 페이지 하단 공통 빈 상태 안내 (필터·검색으로 아무것도 남지 않았을 때)
  const emptyEl = $("#empty-state");
  if (emptyEl) {
    const hasAny = visibleWebinars().length > 0;
    emptyEl.classList.toggle("hidden", hasAny);
    emptyEl.textContent = state.query ? "검색어와 일치하는 웨비나가 없습니다." : "표시할 웨비나가 없습니다.";
  }
}

// scroll the list so today's (or the nearest upcoming) group is at the top
function scrollListToToday() {
  requestAnimationFrame(() => {
    const el = document.getElementById("list-today-anchor");
    if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
  });
}

function escapeHtml(s) {
  return String(s || "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])
  );
}

// --- init -------------------------------------------------------------------
function bindEvents() {
  if (state.view === "calendar") {
    const shiftMonth = (by) => {
      const t = state.cursor.y * 12 + state.cursor.m + by;
      state.cursor = { y: Math.floor(t / 12), m: t % 12 };
      render();
    };
    $("#prev-month").onclick = () => shiftMonth(-1);
    $("#next-month").onclick = () => shiftMonth(1);
    $("#today-btn").onclick = () => { state.cursor = kstMonthOf(new Date()); render(); };
  }
  document.querySelectorAll("[data-close]").forEach((el) => (el.onclick = closeModal));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeModal(); });
  const icsHelp = $("#ics-help");
  if (icsHelp) icsHelp.onclick = (e) => { e.preventDefault(); openIcsHelp(); };

  // 키워드 검색 (달력·목록 페이지에만 있음)
  const search = $("#webinar-search");
  const clearBtn = $("#webinar-search-clear");
  if (search) {
    search.addEventListener("input", () => {
      state.query = search.value.trim().toLocaleLowerCase();
      if (clearBtn) clearBtn.hidden = search.value.length === 0;
      render();
    });
  }
  if (clearBtn) {
    clearBtn.onclick = () => {
      if (search) { search.value = ""; search.focus(); }
      state.query = "";
      clearBtn.hidden = true;
      render();
    };
  }
}

async function load() {
  try {
    const res = await fetch(`${ROOT}webinars.json`, { cache: "no-store" });
    const data = await res.json();
    state.webinars = data.webinars || data || [];
    if (data.generated_at) {
      const k = kst(new Date(data.generated_at));
      $("#updated").textContent = `업데이트: ${k.y}.${pad(k.m + 1)}.${pad(k.d)} ${pad(k.h)}:${pad(k.mi)} KST`;
    }
    // jump cursor to the earliest upcoming webinar's month, if any
    const todayKey = dayKey(new Date());
    const upcoming = state.webinars
      .map((w) => parseDate(w.start_kst))
      .filter((d) => d && dayKey(d) >= todayKey)
      .sort((a, b) => a - b);
    if (upcoming.length) state.cursor = kstMonthOf(upcoming[0]);
  } catch (e) {
    console.error("failed to load webinars.json", e);
    $("#updated").textContent = "데이터를 불러오지 못했습니다.";
  }
  render();
  if (state.view === "list") scrollListToToday();
}

// start once the access-code gate (assets/site.js) has unlocked the site
(window.siteUnlocked || Promise.resolve()).then(() => {
  bindEvents();
  load();
});

// --- dashboard: when webinars happen (weekday × start hour) + the next 14 days ---
// Reads only state.webinars (webinars.json, already loaded). Times are KST via kst().
function renderTimingPanel() {
  const view = document.getElementById("dashboard-view");
  if (!view || !state.webinars.length) return;
  let box = document.getElementById("timing-panel");
  if (!box) {
    box = document.createElement("section");
    box.id = "timing-panel";
    box.className = "timing-panel";
    box.setAttribute("aria-labelledby", "timing-title");
    view.appendChild(box);
  }
  const ROWS = [1, 2, 3, 4, 5, 6, 0]; // 월 … 일 (kst().wd: 0 = 일)
  const COLS = ["09", "10", "11", "12", "13", "14", "15", "16", "17+"];
  const colOf = (h) => (h >= 17 ? 8 : h < 9 ? 0 : h - 9);
  const grid = ROWS.map(() => COLS.map(() => 0));
  const undated = ROWS.map(() => 0);
  let timed = 0, dateOnly = 0, noDate = 0;
  for (const w of state.webinars) {
    const d = parseDate(w.start_kst);
    if (!d) { noDate++; continue; }
    const k = kst(d);
    const r = ROWS.indexOf(k.wd);
    if (isDateOnly(w.start_kst)) { undated[r]++; dateOnly++; continue; }
    grid[r][colOf(k.h)]++; timed++;
  }
  const max = Math.max(1, ...grid.flat(), ...undated);
  let best = { n: 0 };
  grid.forEach((row, r) => row.forEach((n, c) => { if (n > best.n) best = { n, r, c }; }));
  const rowSum = (r) => grid[r].reduce((a, b) => a + b, 0) + undated[r];
  const cell = (n, label) => `<td class="tm-cell${n / max > 0.55 ? " hot" : ""}" style="--a:${(n / max).toFixed(3)}" title="${label}: ${n}건">${n || ""}</td>`;
  const heat = `
    <div class="tm-scroll"><table class="tm-heat" aria-describedby="timing-heat-sub">
      <caption class="sr-only">요일별·시작 시각별 웨비나 건수</caption>
      <thead><tr><th scope="col">요일</th>${COLS.map((c) => `<th scope="col">${c}시</th>`).join("")}<th scope="col">시간<br>미정</th><th scope="col">합계</th></tr></thead>
      <tbody>${ROWS.map((wd, r) => `<tr><th scope="row">${WEEKDAYS[wd]}</th>${grid[r].map((n, c) => cell(n, `${WEEKDAYS[wd]} ${COLS[c]}시`)).join("")}${cell(undated[r], `${WEEKDAYS[wd]} 시간 미정`)}<td class="tm-sum">${rowSum(r)}</td></tr>`).join("")}</tbody>
    </table></div>`;

  // next 14 days (KST), one column per day
  const now = kst(new Date());
  const startUtc = Date.UTC(now.y, now.m, now.d);
  const days = [];
  for (let i = 0; i < 14; i++) {
    const t = new Date(startUtc + i * 86400000);
    const key = ymd(t.getUTCFullYear(), t.getUTCMonth(), t.getUTCDate());
    days.push({ key, d: t.getUTCDate(), m: t.getUTCMonth() + 1, wd: t.getUTCDay(), n: 0, bySite: {} });
  }
  const byKey = Object.fromEntries(days.map((x) => [x.key, x]));
  for (const w of state.webinars) {
    const d = parseDate(w.start_kst);
    const day = d && byKey[dayKey(d)];
    if (!day) continue;
    day.n++;
    day.bySite[w.source] = (day.bySite[w.source] || 0) + 1;
  }
  const dmax = Math.max(1, ...days.map((x) => x.n));
  const total14 = days.reduce((a, x) => a + x.n, 0);
  const strip = `
    <div class="tm-days" role="img" aria-label="오늘부터 14일간 날짜별 웨비나 ${total14}건">${days.map((x, i) => {
      const segs = Object.entries(x.bySite).sort((a, b) => b[1] - a[1]).map(([k, v]) =>
        `<span style="height:${(v / dmax) * 100}%;background:${SRC_HEX[k] || "#868e96"}" title="${SOURCES[k]?.name || k} ${v}건"></span>`).join("");
      return `<div class="tm-day${i === 0 ? " is-today" : ""}${x.wd === 0 || x.wd === 6 ? " is-weekend" : ""}" title="${x.m}/${x.d} (${WEEKDAYS[x.wd]}) ${x.n}건">
        <b>${x.n || ""}</b><div class="tm-col">${segs}</div><small>${x.d}<br>${WEEKDAYS[x.wd]}</small></div>`;
    }).join("")}</div>`;

  box.innerHTML = `
    <span class="editorial-kicker">WHEN</span>
    <h2 id="timing-title">언제 열리나 — 요일 × 시작 시각</h2>
    <p class="card-sub" id="timing-heat-sub">전체 수집 ${state.webinars.length}건 중 시간 표기 ${timed}건 · 날짜만 ${dateOnly}건 · 일정 미정 ${noDate}건. 색이 진할수록 많이 열린 시간대입니다.${best.n ? ` 가장 많은 칸: <strong>${WEEKDAYS[ROWS[best.r]]}요일 ${COLS[best.c]}시 (${best.n}건)</strong>.` : ""}</p>
    ${heat}
    <h3 class="tm-h3">다가오는 14일</h3>
    <p class="card-sub">오늘(${now.m + 1}/${now.d})부터 14일간 날짜별 건수 ${total14}건 · 색 = 사이트, 굵은 테두리 = 오늘, 회색 바탕 = 주말</p>
    ${strip}
    <p class="schedule-source">근거: <a href="${ROOT}webinars.json">수집 데이터 (JSON)</a>의 start_kst(한국 시간) 산출 · 시작 시각이 00:00인 건은 '시간 미정'으로 따로 셉니다.</p>`;
}
