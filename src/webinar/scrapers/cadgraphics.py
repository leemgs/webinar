"""CADGraphics (캐드앤그래픽스) CNG TV scraper — https://www.cadgraphics.co.kr.

The CNG TV broadcast list (``index.php?pages=tv&sub=tv01``) is server-rendered
and sorted by event date, newest first, 16 cards per page. A card holds

* the title (``.list_subject``),
* "발표자 : …" and "행사일 : 2026-12-14 15:00 ~ 16:00 (60분)" (``.list_info``),
* a poster (inline ``background: url(...)``), and
* the detail id in ``onclick="goview('659','')"`` — the page is
  ``newsview.php?pages=tv&sub=tv01&catecode=&num=659``.

An upcoming broadcast also carries a "사전등록" button. Past broadcasts stay on
the list (this is also the replay archive), so pages are walked
(``&no=16``, ``&no=32`` …) until a whole page lies before the retention window;
nothing is dropped silently — a card without a readable date is logged.

The detail page adds the introduction text and the "경품 안내" banner image(s);
if it cannot be read the card's own data is kept.
"""
from __future__ import annotations

import logging
import re
from datetime import timedelta

from ..storage import KEEP_DAYS
from .base import BaseScraper, clean, now_kst, parse_date, parse_time_range, to_iso_kst

log = logging.getLogger(__name__)

PAGE_SIZE = 16
MAX_PAGES = 5
HOST = "캐드앤그래픽스"
_GOVIEW = re.compile(r"goview\(\s*['\"]?(\d+)")
_SCHEDULE = re.compile(r"행사일\s*:?\s*(20\d{2}-\d{2}-\d{2})([^()]*)")
_BG_URL = re.compile(r"url\(\s*['\"]?([^'\")]+)['\"]?\s*\)")
_ORG = re.compile(r"\(([^()]+)\)")
# where the introduction ends in the detail body
_INTRO_END = ("세션 안내", "경품 안내", "참여 안내", "등록 안내", "발표자 소개", "발표자 및 사회자 소개",
              "이런 분들께", "행사 관련 문의")
# the 경품 안내 block ends at the next heading, or at its "* 상기 경품은 …" footnote
_PRIZE_END = ("참여 안내", "등록 안내", "참여 프로세스 안내", "행사 관련 문의", "발표자", "*")
_PRIZE_HEADING = "경품 안내"


def organisations(presenter: str) -> str:
    """The companies in "홍길동 수석(회사A), 김철수 박사(회사B)" -> "회사A, 회사B"."""
    seen: list[str] = []
    for org in _ORG.findall(presenter):
        org = " ".join(org.split())
        if org and org not in seen:
            seen.append(org)
    return ", ".join(seen)


class Scraper(BaseScraper):
    # --- discovery ------------------------------------------------------------
    def fetch(self, browser):
        cutoff = (now_kst() - timedelta(days=KEEP_DAYS)).date().isoformat()
        events: dict[str, object] = {}
        seen: set[str] = set()
        pages = 0
        for number in range(MAX_PAGES):
            url = self.listing_url if number == 0 else f"{self.listing_url}&no={number * PAGE_SIZE}"
            html = self._page(browser, url)
            if not html:
                if number == 0:
                    log.error("[cadgraphics] list %s did not load — nothing recorded this run", url)
                    return []
                break
            cards = self.cards(html)
            fresh = {num: w for num, w in cards.items() if num not in seen}
            if not fresh:
                break  # empty page, or the site repeated the previous one
            pages += 1
            seen.update(fresh)
            days = [w.start_kst[:10] for w in fresh.values()]
            for num, w in fresh.items():
                if w.start_kst[:10] >= cutoff:
                    events[num] = w
            if all(d < cutoff for d in days):
                break  # newest first: this whole page is before the window, so are the rest
            if number == MAX_PAGES - 1:
                log.warning("[cadgraphics] page %d still had in-window broadcasts — "
                            "raise MAX_PAGES to see more", number + 1)

        for num, webinar in events.items():
            self._enrich(browser, num, webinar)
        log.info("[cadgraphics] %d page(s), %d cards -> %d broadcasts in the window",
                 pages, len(seen), len(events))
        return sorted(events.values(), key=lambda w: w.start_kst)

    def _page(self, browser, url: str) -> str:
        for _ in range(2):
            html = browser.get_html(url, wait_selector="body", wait_ms=500, timeout_ms=30000)
            if html:
                return html
        log.warning("[cadgraphics] could not load %s", url)
        return ""

    def detail_url(self, num: str) -> str:
        return f"{self.base_url}/newsview.php?pages=tv&sub=tv01&catecode=&num={num}"

    # --- the list -------------------------------------------------------------
    def cards(self, html: str) -> dict[str, object]:
        """num -> Webinar for every readable card on a list page."""
        out: dict[str, object] = {}
        for box in self.soup(html).select(".list_box"):
            link = box.select_one("a[onclick*='goview']")
            m = _GOVIEW.search(link.get("onclick", "")) if link else None
            title_el = box.select_one(".list_subject")
            title = " ".join(clean(title_el.get_text(" ")).split()) if title_el else ""
            if not m or not title:
                log.warning("[cadgraphics] skipped a list card without id/title: %.80s",
                            " ".join(box.get_text(" ").split()))
                continue
            num = m.group(1)
            text = " ".join(box.get_text(" ").split())
            when = _SCHEDULE.search(text)
            d = parse_date(when.group(1)) if when else None
            if not d:
                log.warning("[cadgraphics] #%s %r: no readable 행사일 — skipped", num, title)
                continue
            start, end = parse_time_range(when.group(2))
            presenter = ""
            for info in box.select(".list_info"):
                t = " ".join(info.get_text(" ").split())
                if t.startswith("발표자"):
                    presenter = t.split(":", 1)[-1].strip()
            thumb = ""
            img = box.select_one(".tv_img .img")
            bg = _BG_URL.search(img.get("style", "")) if img else None
            if bg:
                thumb = self.https(self.abs_url(bg.group(1)))
            url = self.detail_url(num)
            webinar = self.new_webinar(
                title=title, url=url, register_url=url, start_kst=to_iso_kst(d, start),
                end_kst=to_iso_kst(d, end) if start and end and end > start else None,
                host=organisations(presenter) or HOST, thumbnail=thumb,
                description=f"발표자: {presenter}" if presenter else "")
            out[num] = webinar
        return out

    # --- one broadcast --------------------------------------------------------
    def _enrich(self, browser, num: str, webinar) -> None:
        html = self._page(browser, webinar.url)
        if not html:
            log.warning("[cadgraphics] #%s: detail page unreadable — keeping the list card's data", num)
            return
        self.apply_detail(webinar, self.soup(html))

    def apply_detail(self, webinar, soup) -> None:
        """Introduction text (+ any giveaway text) and the 경품 안내 banner image(s)."""
        body = soup.select_one(".bodyarea")
        if body:
            lines = [" ".join(line.split()) for line in body.get_text("\n").split("\n")]
            lines = [line for line in lines if line.strip("\xa0 ")]
            intro: list[str] = []
            for line in lines:
                if line.startswith(_INTRO_END):
                    break
                if line != webinar.title:
                    intro.append(line)
            prize_text = self._prize_lines(lines)
            parts = [webinar.description, " ".join(intro)[:400]]
            if prize_text:  # prizes.apply() classifies this text, one clause per giveaway
                parts.append(" · ".join(prize_text))
            webinar.description = "\n".join(p for p in parts if p)[:700]
            images = self._prize_images(body)
            if images:
                webinar.prize_images = images
        og = soup.select_one("meta[property='og:image']")
        if not webinar.thumbnail and og and og.get("content"):
            webinar.thumbnail = self.https(og["content"])

    @staticmethod
    def _prize_lines(lines: list[str]) -> list[str]:
        """Text lines of the "경품 안내" block (none when it is only a banner image)."""
        out: list[str] = []
        inside = False
        for line in lines:
            if not inside:
                inside = line.startswith(_PRIZE_HEADING) and len(line) <= len(_PRIZE_HEADING) + 2
            elif line.startswith(_PRIZE_END):
                break
            else:
                out.append(line)
        return out

    def _prize_images(self, body) -> list[str]:
        """Images of the "경품 안내" block: from its heading to the next heading or footnote."""
        out: list[str] = []
        inside = False
        for el in body.descendants:
            name = getattr(el, "name", None)
            if name is None:  # a text node
                text = " ".join(str(el).split())
                if not inside:
                    inside = text.startswith(_PRIZE_HEADING) and len(text) <= len(_PRIZE_HEADING) + 2
                elif text.startswith(_PRIZE_END):
                    break
            elif name == "img" and inside:
                src = el.get("src") or el.get("data-src") or ""
                if src and not src.startswith("data:"):
                    src = self.https(self.abs_url(src))
                    if src not in out:
                        out.append(src)
        return out
