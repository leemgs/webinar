"""Read/write the aggregated webinar dataset (data/webinars.json)."""
from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from .config import DATA_DIR, WEBINARS_JSON
from .models import Webinar

KST = ZoneInfo("Asia/Seoul")

log = logging.getLogger(__name__)

# how long a finished webinar stays in the dataset (scrapers use it as their window)
KEEP_DAYS = 60


def load_webinars() -> list[Webinar]:
    if not WEBINARS_JSON.exists():
        return []
    with open(WEBINARS_JSON, encoding="utf-8") as f:
        raw = json.load(f)
    items = raw.get("webinars", raw) if isinstance(raw, dict) else raw
    return [Webinar.from_dict(d) for d in items]


def save_webinars(webinars: list[Webinar]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": datetime.now(KST).isoformat(),
        "count": len(webinars),
        "webinars": [w.to_dict() for w in _sorted(webinars)],
    }
    with open(WEBINARS_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def _sorted(webinars: list[Webinar]) -> list[Webinar]:
    return sorted(webinars, key=lambda w: (w.start_kst or "9999", w.source))


def is_upcoming(w: Webinar, grace_hours: int = 2) -> bool:
    """True if the webinar hasn't started (minus a small grace) or has no date."""
    if not w.start_kst:
        return True
    try:
        start = datetime.fromisoformat(w.start_kst)
    except ValueError:
        return True
    return start >= datetime.now(KST) - timedelta(hours=grace_hours)


def merge(existing: list[Webinar], scraped: list[Webinar]) -> list[Webinar]:
    """Merge freshly scraped webinars into the existing set.

    Preserves the `registered` flag and any manually-enriched prizes from the
    existing record; refreshes scrapeable fields from the new scrape.
    """
    by_id = {w.id: w for w in existing}
    for w in scraped:
        old = by_id.get(w.id)
        if old:
            w.registered = old.registered or w.registered
            if old.prizes and not w.prizes:
                w.prizes = old.prizes
        by_id[w.id] = w
    return list(by_id.values())


def prune_past(webinars: list[Webinar], keep_days: int = KEEP_DAYS) -> list[Webinar]:
    """Drop webinars that ended more than keep_days ago (keeps recent history)."""
    cutoff = datetime.now(KST) - timedelta(days=keep_days)
    out = []
    for w in webinars:
        if not w.start_kst:
            out.append(w)
            continue
        try:
            start = datetime.fromisoformat(w.start_kst)
        except ValueError:
            out.append(w)
            continue
        if start >= cutoff:
            out.append(w)
    return out


# A broadcast that two sites both list: {source that is dropped: source that is kept}.
# CNG TV (캐드앤그래픽스) is produced with 토크아이티, which lists the same broadcast
# (same title, same start) — one calendar entry is enough.
SYNDICATED = {"cadgraphics": "talkit"}
_FILL = ("host", "description", "thumbnail", "prize_images")


def _title_key(title: str) -> str:
    return re.sub(r"[\W_]+", "", title or "").lower()


def _same_title(a: str, b: str) -> bool:
    """Equal, ignoring spaces/punctuation/case — or one holds the other ("[회사]" suffixes)."""
    ka, kb = _title_key(a), _title_key(b)
    if not ka or not kb:
        return False
    short, long_ = sorted((ka, kb), key=len)
    return short == long_ or (len(short) >= 8 and short in long_)


def merge_syndicated(webinars: list[Webinar]) -> list[Webinar]:
    """Fold a broadcast listed by two sites into the kept site's record.

    The dropped site's record is removed when the kept site has the same title
    and start (to the minute); whatever the kept record lacks (host, description,
    thumbnail, prize images) is filled in from it. Runs on every save, so a
    dropped site's re-scraped record never comes back.
    """
    kept: dict[tuple[str, str], list[Webinar]] = {}
    for w in webinars:
        if w.source in SYNDICATED.values() and w.start_kst:
            kept.setdefault((w.source, w.start_kst[:16]), []).append(w)
    out: list[Webinar] = []
    folded: dict[str, int] = {}
    for w in webinars:
        target = SYNDICATED.get(w.source)
        twin = None
        if target and w.start_kst:
            twin = next((t for t in kept.get((target, w.start_kst[:16]), [])
                         if _same_title(t.title, w.title)), None)
        if not twin:
            out.append(w)
            continue
        for field in _FILL:
            if not getattr(twin, field) and getattr(w, field):
                setattr(twin, field, getattr(w, field))
        twin.registered = twin.registered or w.registered
        folded[f"{w.source}->{target}"] = folded.get(f"{w.source}->{target}", 0) + 1
    for pair, n in folded.items():
        log.info("merged %d duplicate broadcast(s) (%s)", n, pair)
    return out
