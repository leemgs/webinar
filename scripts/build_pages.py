"""Generate the GitHub Pages HTML: one page per menu, each with its own URL.

    docs/dashboard/index.html   → https://leemgs.github.io/webinar/dashboard/
    docs/calendar/index.html    → https://leemgs.github.io/webinar/calendar/
    docs/list/index.html        → https://leemgs.github.io/webinar/list/
    docs/index.html             → forwards to calendar/ (the default view)

Every page carries only its own view; the shared header, menu and footer live
here once. Run `python scripts/build_pages.py` after editing this file
(tests/test_pages.py fails when the committed pages are out of date).
"""
from __future__ import annotations

import sys
from html import escape
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"
ASSET_VERSION = 21  # bump to bust browser caches of assets/app.js, site.js + style.css

# (key, menu label, page title, description)
VIEWS = [
    ("dashboard", "대시보드", "대시보드", "국내 IT 웨비나 통계 대시보드 — 사이트별·기술 종목별·월별 웨비나 추이"),
    ("calendar", "달력", "웨비나 달력", "국내 IT 웨비나 월별 일정 달력과 경품 정보"),
    ("list", "목록", "웨비나 목록", "국내 IT 웨비나 일정 목록(날짜순)과 경품 정보"),
]
DEFAULT_VIEW = "calendar"

SITES = [  # (name, color, url) — the "웨비나 사이트 바로가기" links
    ("올쇼TV", "#e8590c", "https://www.allshowtv.com"),
    ("쉐어드IT", "#2f9e44", "https://www.sharedit.co.kr/posts?post_type_id=4"),
    ("DD튜브", "#1971c2", "https://www.ddtube.co.kr"),
    ("e4ds", "#9c36b5", "https://www.e4ds.com/webinar.asp"),
    ("토크아이티", "#e8478b", "https://talkit.tv/main/webinars/upcoming"),
    ("두비즈", "#0c8599", "https://dubiz.co.kr/onoffmix/"),
    ("CLOIT:ON", "#f08c00", "https://webinar.cloit.com"),
    ("채널온TV", "#6741d9", "https://chontv.com"),
    ("ZDNet", "#c92a2a", "https://itsight.zdnet.co.kr/"),
    ("캐드앤그래픽스", "#5f7a1f", "https://www.cadgraphics.co.kr/index.php?pages=tv&sub=tv01"),
]

FILTERS = """
      <div class="filters">
        <div id="source-filters" class="chip-group" aria-label="출처 필터"></div>
        <div id="prize-filters" class="chip-group" aria-label="경품 필터"></div>
      </div>
      <div class="search-row">
        <label class="visually-hidden" for="webinar-search">웨비나 검색</label>
        <input id="webinar-search" type="search" placeholder="웨비나 제목·주최·태그 검색 (예: AI, 보안, IBM)" autocomplete="off" />
        <button type="button" id="webinar-search-clear" aria-label="검색어 지우기" hidden>✕</button>
      </div>"""

SECTIONS = {
    "dashboard": """
    <section id="dashboard-view" class="view" aria-label="웨비나 통계 대시보드"></section>""",
    "calendar": """
    <section id="calendar-view" class="view" aria-label="웨비나 달력">
      <div class="cal-nav">
        <button id="prev-month" aria-label="이전 달">‹</button>
        <h2 id="cal-title"></h2>
        <button id="next-month" aria-label="다음 달">›</button>
        <button id="today-btn" class="today-btn">오늘</button>
      </div>
      <div class="cal-weekdays">
        <span>일</span><span>월</span><span>화</span><span>수</span><span>목</span><span>금</span><span>토</span>
      </div>
      <div id="calendar-grid" class="cal-grid"></div>
    </section>""",
    "list": """
    <section id="list-view" class="view" aria-label="웨비나 목록"></section>""",
}


READ_GUIDES = {
    "dashboard": ("통계의 범위를 먼저 확인하세요", [
        ("전체와 조건", "대시보드는 전체 수집 기록이 기준이며 각 차트의 월·사이트 선택은 해당 차트에만 적용됩니다."),
        ("건수와 확정 여부", "집계 건수는 수집 기록 수입니다. 시간 표기와 날짜만 있는 건을 구분해 보고 실제 일정은 원문에서 확인하세요."),
        ("비교에서 일정으로", "날짜 확인은 달력, 제목 검색과 개별 일정 확인은 목록을 이용합니다."),
    ]),
    "calendar": ("달력에서 날짜를 정한 뒤 원문을 확인하세요", [
        ("선택 월", "달력 이동 버튼으로 보는 월을 바꾸고 출처·경품·검색 필터를 적용합니다."),
        ("날짜와 시간", "날짜만 있는 웨비나는 정확한 시작 시간이 아직 제공되지 않은 기록입니다."),
        ("참가 조건", "주최 사이트에서 시간·등록 조건을 확인한 후 필요하면 캘린더에 추가하세요."),
    ]),
    "list": ("검색과 필터로 필요한 일정만 읽으세요", [
        ("출처·경품", "출처와 경품 필터, 검색어로 목록을 좁힙니다."),
        ("예정과 지난 행사", "지난 일정 숨기기와 예정·지난 건수를 확인해 참가 후보를 골라냅니다."),
        ("원문 검증", "제목을 선택하고 주최 사이트에서 정확한 시간과 참가 조건을 확인하세요."),
    ]),
}


def read_guide(view: str) -> str:
    title, cards = READ_GUIDES[view]
    cells = "".join(f"<li><strong>{escape(a)}</strong><span>{escape(b)}</span></li>" for a, b in cards)
    return (f'<section class="editorial-guide" aria-label="{escape(title)}">'
            f'<span class="editorial-kicker">VIEW GUIDE</span><h2>{escape(title)}</h2><ol>{cells}</ol>'
            '<p>근거: <a href="../webinars.json">수집 데이터</a> · '
            '<a href="../dashboard/">대시보드</a> · <a href="../calendar/">달력</a> · <a href="../list/">목록</a></p></section>')


def page(view: str) -> str:
    root = "../"
    _, label, title, desc = next(v for v in VIEWS if v[0] == view)
    menu = "\n".join(
        f'        <a href="{root}{key}/"'
        + (' class="active" aria-current="page"' if key == view else "")
        + f">{name}</a>"
        for key, name, _, _ in VIEWS
    )
    sites = "\n".join(
        f'          <a class="site-link" style="--site-color:{color}" href="{escape(url)}" target="_blank"'
        f' rel="noopener noreferrer"><span class="site-link-dot"></span>{name} <span aria-hidden="true">↗</span></a>'
        for name, color, url in SITES
    )
    return f"""<!DOCTYPE html>
<!-- generated by scripts/build_pages.py — edit that file, not this one -->
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title} · 웨비나 허브</title>
  <meta name="description" content="{escape(desc)} (올쇼TV, 쉐어드IT, DD튜브, e4ds, 토크아이티, 두비즈, CLOIT:ON, 채널온TV, ZDNet, 캐드앤그래픽스)" />
  <link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin />
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css" />
  <link rel="stylesheet" href="{root}assets/style.css?v={ASSET_VERSION}" />
  <!-- access-code gate: runs before the body renders (see assets/site.js) -->
  <script src="{root}assets/site.js?v={ASSET_VERSION}"></script>
</head>
<body data-view="{view}" data-root="{root}">
  <header class="site-header">
    <div class="wrap">
      <div class="brand">
        <a class="brand-link" href="{root}{DEFAULT_VIEW}/" title="웨비나 허브 홈">
          <h1>📡 웨비나 허브</h1>
        </a>
        <p class="tagline">국내 IT 웨비나 월별 일정 · 경품 정보</p>
      </div>
      <div class="header-meta">
        <div class="ics-box">
          <a class="ics-link" href="{root}webinars.ics" title="구글 캘린더에서 URL로 구독">📅 캘린더 구독(ICS)</a>
          <button id="ics-help" class="help-btn" type="button" aria-label="구글 캘린더 구독 방법 도움말" title="구글 캘린더 구독 방법">?</button>
        </div>
        <span id="updated" class="updated"></span>
      </div>
    </div>
  </header>

  <main class="wrap">
    <section class="controls">
      <nav class="site-directory" aria-labelledby="site-directory-title">
        <span id="site-directory-title" class="site-directory-title">🔗 웨비나 사이트 바로가기</span>
        <div id="site-links" class="site-links">
{sites}
        </div>
      </nav>

      <nav class="view-toggle" aria-label="보기 메뉴">
{menu}
      </nav>
{FILTERS if view != "dashboard" else ""}
    </section>
    {read_guide(view)}
{SECTIONS[view]}

    <p id="empty-state" class="empty hidden">표시할 웨비나가 없습니다.</p>
  </main>

  <div id="modal" class="modal hidden" role="dialog" aria-modal="true">
    <div class="modal-backdrop" data-close></div>
    <div class="modal-card">
      <button class="modal-close" data-close aria-label="닫기">×</button>
      <div id="modal-body"></div>
    </div>
  </div>

  <footer class="site-footer">
    <div class="wrap">
      <p>매일 자동 수집 · <a href="https://github.com/leemgs/webinar" id="repo-link">webinar</a></p>
      <p class="disclaimer">모든 일정 시간은 접속 위치와 관계없이 <b>한국 표준시(KST, UTC+9)</b> 기준입니다.</p>
      <p class="disclaimer">일정·경품 정보는 각 사이트 기준이며 변경될 수 있습니다. 정확한 내용은 원문 링크에서 확인하세요.</p>
    </div>
  </footer>

  <script src="{root}assets/app.js?v={ASSET_VERSION}"></script>
</body>
</html>
"""


def root_redirect() -> str:
    target = f"{DEFAULT_VIEW}/"
    return f"""<!DOCTYPE html>
<!-- generated by scripts/build_pages.py — edit that file, not this one -->
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <title>웨비나 허브</title>
  <meta http-equiv="refresh" content="0; url={target}" />
  <link rel="canonical" href="{target}" />
  <script>location.replace("{target}" + location.search + location.hash);</script>
</head>
<body>
  <p><a href="{target}">웨비나 달력으로 이동</a> · <a href="dashboard/">대시보드</a> · <a href="list/">목록</a></p>
</body>
</html>
"""


def outputs() -> dict[Path, str]:
    out = {DOCS / "index.html": root_redirect()}
    for key, *_ in VIEWS:
        out[DOCS / key / "index.html"] = page(key)
    return out


def main(argv: list[str]) -> int:
    check = "--check" in argv
    stale = []
    for path, html in outputs().items():
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != html:
                stale.append(path)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(html, encoding="utf-8")
        print(f"wrote {path.relative_to(DOCS.parent)}")
    if stale:
        print("out of date (run python scripts/build_pages.py):", *map(str, stale), sep="\n  ")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
