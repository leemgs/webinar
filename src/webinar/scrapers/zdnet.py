"""ZDNet Korea IT'Sight (itsight.zdnet.co.kr) scraper.

Nothing may slip through, so an event is *discovered* from every place the site
lists it and its *schedule and title come from its own detail page*:

* the home page — every link to ``webinar/{slug}`` or ``conference/{slug}``,
  whether it sits in the hero slider or in a ``.blogs`` card (a card's tag,
  date and time are only hints), and
* the full list ``/list``, ``/list/2`` … (newest first, 12 per page, titles
  only — no dates): pages are walked until a whole page lies before the
  retention window, so a busy period with more events than the home page
  shows is still complete.

The detail page's header (``.welcome-message``) holds the schedule line
("2026년 12월 1일(화) 14:00 ~ 15:00", or "일시 2026.12.10(목) 09:00~17:20") and
every title line — headline *and* subtitle. The card/``og:title`` text is the
short headline; the lines of the header that it does not contain are the
subtitle, appended as "headline - subtitle". A page without a schedule is an
on-demand recording and is skipped. Its EVENT section (``section#pricing``)
holds the giveaways: the text becomes the description (prizes.apply() classifies
it, one clause per giveaway) and the images are the prize images.

Anything that cannot be turned into an event is logged, never dropped silently.
"""
from __future__ import annotations

import logging
import re
from datetime import timedelta
from urllib.parse import urlparse

from bs4 import Comment, NavigableString

from ..storage import KEEP_DAYS
from .base import BaseScraper, clean, now_kst, parse_date, parse_time_range, to_iso_kst

log = logging.getLogger(__name__)

_PRIZE_SECTION = "section#pricing"
MAX_LIST_PAGES = 6
# an event page: /webinar/{slug} or /conference/{slug} (relative or absolute);
# sub-pages such as /webinar/{slug}/join are not events
_EVENT_LINK = re.compile(r"(?:^|/)(webinar|conference)/([^/?#\s]+)/?(?:[?#]|$)")
_DATE = re.compile(r"20\d{2}\s*[.년/-]\s*\d{1,2}\s*[.월/-]\s*\d{1,2}")
_BLOCK = {"div", "p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "ul", "ol", "section", "header", "table", "tr"}
_SITE_TITLES = {"zdnet korea - it'sight", "it'sight"}


def event_link(href: str | None) -> tuple[str, str] | None:
    """(kind, slug) when `href` is an event page, else None."""
    m = _EVENT_LINK.search(href or "")
    return (m.group(1), m.group(2)) if m else None


def _norm(text: str) -> str:
    """Compare titles ignoring spaces, punctuation and case."""
    return re.sub(r"[\s,.:;·•!?'\"‘’“”()\[\]/\-–—]+", "", text).lower()


def _lines(node) -> list[str]:
    """The visible text lines of `node`: block tags and <br> break lines, inline tags do not."""
    out = [""]

    def walk(n):
        for child in n.children:
            if isinstance(child, Comment):
                continue
            if isinstance(child, NavigableString):
                out[-1] += str(child)
            elif child.name == "br":
                out.append("")
            elif child.name in ("script", "style"):
                continue
            elif child.name in _BLOCK:
                out.append("")
                walk(child)
                out.append("")
            else:
                walk(child)

    walk(node)
    return [" ".join(line.split()) for line in out if line.strip()]


def compose_title(headline: str | None, lines: list[str]) -> str:
    """"headline - subtitle": the header lines the headline does not already contain."""
    if not headline:
        return " ".join(lines)
    h = _norm(headline)
    extra = [line for line in lines if _norm(line) and _norm(line) not in h]
    return f"{headline} - {' '.join(extra)}" if extra else headline


class Scraper(BaseScraper):
    # --- discovery ------------------------------------------------------------
    def fetch(self, browser):
        cutoff = (now_kst() - timedelta(days=KEEP_DAYS)).date().isoformat()
        events: dict[str, object] = {}       # slug -> Webinar (scheduled, inside the window)
        outside: set[str] = set()            # slug -> resolved, but old / on-demand / no schedule
        dates: dict[str, str | None] = {}    # slug -> start day, None = no schedule

        def resolve(kind: str, slug: str, hint: dict) -> str | None:
            if slug in dates:
                return dates[slug]
            tag = hint.get("tag", "")
            if "온디맨드" in tag:  # a recording: cards carry a running time, not a schedule
                dates[slug] = None
                outside.add(slug)
                return None
            hint_day = (hint.get("start_kst") or "")[:10]
            if hint_day and hint_day < cutoff:  # the card already says it is older than we keep
                dates[slug] = hint_day
                outside.add(slug)
                return hint_day
            webinar = self._event(browser, kind, slug, hint)
            if webinar is None:
                dates[slug] = None
                outside.add(slug)
                return None
            dates[slug] = webinar.start_kst[:10]
            if dates[slug] >= cutoff:
                events[slug] = webinar
            else:
                outside.add(slug)
            return dates[slug]

        home = self._page(browser, self.listing_url)
        if not home:
            log.error("[zdnet] home page %s did not load — nothing recorded this run", self.listing_url)
            return []
        home_links = self.links(home)
        for slug, (kind, hint) in home_links.items():
            resolve(kind, slug, hint)

        list_links: dict[str, tuple[str, dict]] = {}
        for number in range(1, MAX_LIST_PAGES + 1):
            url = self.abs_url("/list" if number == 1 else f"/list/{number}")
            page = self._page(browser, url)
            links = self.links(page) if page else {}
            fresh = {s: v for s, v in links.items() if s not in list_links}
            if not fresh:
                break  # empty page, or the site repeated the previous one
            list_links.update(fresh)
            page_days = [resolve(kind, slug, hint) for slug, (kind, hint) in fresh.items()]
            dated = [d for d in page_days if d]
            if dated and all(d < cutoff for d in dated):
                break  # newest first: this whole page is before the window, so are the rest
            if number == MAX_LIST_PAGES:
                log.warning("[zdnet] /list still had in-window events on page %d — "
                            "raise MAX_LIST_PAGES to see more", number)

        via_list_only = [s for s in events if s in list_links and s not in home_links]
        log.info("[zdnet] %d home links + %d list links -> %d scheduled events in the window "
                 "(%d on-demand / old / unscheduled); %d found only via /list",
                 len(home_links), len(list_links), len(events), len(outside), len(via_list_only))
        return sorted(events.values(), key=lambda w: w.start_kst)

    def _page(self, browser, url: str) -> str:
        for _ in range(2):
            html = browser.get_html(url, wait_selector="body", wait_ms=500, timeout_ms=30000)
            if html:
                return html
        log.warning("[zdnet] could not load %s", url)
        return ""

    def links(self, html: str) -> dict[str, tuple[str, dict]]:
        """slug -> (kind, hints) for every event link on a page; hints from its card."""
        soup = self.soup(html)
        out: dict[str, tuple[str, dict]] = {}
        site = urlparse(self.base_url).netloc
        for a in soup.select("a[href]"):
            if urlparse(self.abs_url(a.get("href"))).netloc != site:
                continue  # another site's /webinar/ page is not ours
            found = event_link(a.get("href"))
            if found:
                out.setdefault(found[1], (found[0], {}))
        for card in soup.select(".blogs"):  # card text refines the hints
            link = card.select_one("h4 a[href]")
            found = event_link(link.get("href")) if link else None
            if not found or found[1] not in out:
                continue
            hint = out[found[1]][1]
            hint["title"] = " ".join(clean(link.get_text(" ")).split())
            tag = card.select_one(".blog-tag")
            hint["tag"] = clean(tag.get_text()) if tag else ""
            date_text = time_text = ""
            for p in card.select(".blogs__content--meta p"):
                if p.select_one(".fa-calendar-alt"):
                    date_text = clean(p.get_text(" "))
                elif p.select_one(".fa-alarm-clock"):
                    time_text = clean(p.get_text(" "))
            d = parse_date(date_text) if date_text else None
            if d:
                start, end = parse_time_range(time_text)
                hint["start_kst"] = to_iso_kst(d, start)
                hint["end_kst"] = to_iso_kst(d, end) if start and end else None
            img = card.select_one(".blogs__thumb img[src]")
            if img:
                hint["thumbnail"] = self.https(self.abs_url(img.get("src")))
        return out

    # --- one event ------------------------------------------------------------
    def _event(self, browser, kind: str, slug: str, hint: dict):
        """The Webinar for an event page, or None for a recording / unreadable page."""
        url = f"{self.base_url}/{kind}/{slug}"
        html = self._page(browser, url)
        webinar = self.from_detail(url, kind, html, hint) if html else None
        if webinar is None and hint.get("start_kst") and hint.get("title"):
            # the card gave a schedule but the detail page failed: keep the card's data
            log.warning("[zdnet] %s: detail page gave no schedule — recording the card's schedule", slug)
            webinar = self.new_webinar(
                title=hint["title"], url=url, register_url=url, start_kst=hint["start_kst"],
                end_kst=hint.get("end_kst"), thumbnail=hint.get("thumbnail", ""),
                tags=["conference"] if kind == "conference" else [])
        elif webinar is None:
            # a card on the home page is expected to be a live event; a bare /list
            # entry is often an old recording
            (log.warning if hint.get("tag") or hint.get("start_kst") else log.info)(
                "[zdnet] %s: no schedule on %s — on-demand recording or a changed page layout", slug, url)
        return webinar

    def schedule(self, lines: list[str]) -> tuple[int, str, str | None]:
        """(index of the schedule line, start ISO, end ISO) from header lines; (-1, '', None) if none."""
        for i, line in enumerate(lines):
            if _DATE.search(line):
                d = parse_date(line)
                if not d:
                    continue
                start, end = parse_time_range(line[_DATE.search(line).end():])
                return i, to_iso_kst(d, start), (to_iso_kst(d, end) if start and end else None)
        return -1, "", None

    def from_detail(self, url: str, kind: str, html: str, hint: dict | None = None):
        hint = hint or {}
        soup = self.soup(html)
        header = soup.select_one(".welcome-message")
        if not header:
            return None
        lines = _lines(header)
        at, start, end = self.schedule(lines)
        if at < 0:
            return None
        title_lines = [line for line in lines[:at] if not line.startswith("일시")]
        slug = url.rstrip("/").rsplit("/", 1)[-1]
        og = soup.select_one("meta[property='og:title']")
        for candidate in (hint.get("title"), og.get("content") if og else None):
            headline = " ".join((candidate or "").split())
            if headline and _norm(headline) != _norm(slug) and headline.lower() not in _SITE_TITLES:
                break
        else:
            headline = None
        title = compose_title(headline, title_lines)
        if not title:
            return None
        webinar = self.new_webinar(
            title=title, url=url, register_url=url, start_kst=start, end_kst=end,
            thumbnail=hint.get("thumbnail", ""),
            tags=["conference"] if kind == "conference" else [])
        self.apply_detail(webinar, soup)
        return webinar

    def apply_detail(self, webinar, soup) -> None:
        """Giveaway text (→ description, classified by prizes.apply) and images."""
        section = soup.select_one(_PRIZE_SECTION)
        if section:
            # one clause per giveaway (.plan: "좋은 질문" + condition + item),
            # " · "-joined so prizes.extract_prizes() classifies each one
            # (질문 / 설문 / 참여) on its own
            plans = section.select(".plan") or [section]
            parts = [" ".join(clean(plan.get_text(" ")).split()) for plan in plans]
            text = " · ".join(t.removeprefix("EVENT").strip() for t in parts if t)
            if text:
                webinar.description = text[:600]
            images = self.select_prize_images(soup, f"{_PRIZE_SECTION} img")
            if images:
                webinar.prize_images = images
        og = soup.select_one("meta[property='og:image']")
        if not webinar.thumbnail and og and og.get("content"):
            webinar.thumbnail = self.https(og["content"])
