"""Config-driven auto login + webinar registration.

Registration is gated by `register.enabled` in config/sites.yaml AND the
presence of SITE_<KEY>_USER / SITE_<KEY>_PASS env vars. Use --dry-run to walk
the flow (navigate + locate buttons) without submitting anything.
"""
from __future__ import annotations

import argparse
import logging
import re
import sys
from dataclasses import fields

from . import storage
from .browser import Browser
from .config import load_sites, site_credentials
from .models import Webinar
from .profile import Profile, load_profile

log = logging.getLogger(__name__)


def login(page, site_cfg: dict, user: str, password: str, timeout: int = 20000) -> bool:
    """Perform a login using selectors from sites.yaml. Returns success."""
    lc = site_cfg.get("login") or {}
    url = lc.get("url")
    if not url:
        log.warning("no login.url configured")
        return False
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=timeout)
        page.fill(lc["user_selector"], user, timeout=timeout)
        page.fill(lc["pass_selector"], password, timeout=timeout)
        page.click(lc["submit_selector"], timeout=timeout)
        page.wait_for_load_state("networkidle", timeout=timeout)
        log.info("login submitted for %s", url)
        return True
    except Exception as e:
        log.warning("login failed (%s): %s", url, e)
        return False


def register_one(page, site_cfg: dict, webinar: Webinar, dry_run: bool, timeout: int = 20000) -> bool:
    """Navigate to a webinar and click through its registration flow."""
    rc = site_cfg.get("register") or {}
    target = webinar.register_url or webinar.url
    if not target:
        return False
    try:
        page.goto(target, wait_until="domcontentloaded", timeout=timeout)
        btn = page.query_selector(rc.get("button_selector", ""))
        if not btn:
            log.info("[%s] no register button on %s", webinar.source, target)
            return False
        if dry_run:
            log.info("[dry-run] would click register on %s", target)
            return False
        btn.click()
        confirm_sel = rc.get("confirm_selector")
        if confirm_sel:
            try:
                page.click(confirm_sel, timeout=8000)
            except Exception:
                pass
        page.wait_for_load_state("networkidle", timeout=timeout)
        log.info("[%s] registered: %s", webinar.source, webinar.title)
        return True
    except Exception as e:
        log.warning("[%s] register failed for %s: %s", webinar.source, target, e)
        return False


# --- form mode: a sign-up form filled with the registrant's own details --------
# `register.mode: form` in sites.yaml (no site login). Keys:
#   open_selector   button on the webinar page that opens the form (optional)
#   form_selector   the form itself
#   fields          {profile field: input selector (or a list of them, for a detail asked twice)}
#   selects         {profile field: {selector, nth}} react-select drop-downs, picked by the option text
#   required        profile fields the site insists on (empty ones -> nothing is sent)
#   choose          radios/checkboxes to click that are NOT consents (e.g. "no newsletter")
#   consents        required consent checkboxes — only these are ticked, never marketing ones
#   submit_selector button that submits (submit_form: true submits the form itself when the button click is swallowed); failure_words: alert texts that mean it did not go through;
#   already_words: alert texts meaning "this person is already registered" (counted as registered)
FAILURE_WORDS = ("필수", "오류", "실패", "유효한", "입력", "error")


def tick(page, selector: str) -> bool:
    """Tick a checkbox/radio, also when a skin (iCheck) hides the real input."""
    box = page.locator(selector).first
    box.check(force=True, timeout=5000)
    return box.is_checked()


def choose_option(page, selector: str, value: str, nth: int = 0) -> None:
    """Pick `value` in a react-select style drop-down whose text input matches `selector`."""
    box = page.locator(selector).nth(nth)
    box.focus(timeout=5000)
    page.keyboard.press("ArrowDown")  # opens the menu
    options = page.locator("[role=option], [id*='-option-']").filter(has_text=re.compile(rf"^\s*{re.escape(value)}\s*$"))
    options.first.click(timeout=5000)


def fill_form(page, rc: dict, profile: Profile) -> list[str]:
    """Fill the open form; returns the profile fields that were typed in (names only)."""
    typed = []
    for name, selectors in (rc.get("fields") or {}).items():
        value = getattr(profile, name, "")
        if not value:
            continue
        for selector in ([selectors] if isinstance(selectors, str) else selectors):
            page.locator(selector).first.fill(value, timeout=5000)  # a detail may be asked for twice
        typed.append(name)
    for name, cfg in (rc.get("selects") or {}).items():
        value = getattr(profile, name, "")
        if value:
            choose_option(page, cfg["selector"], value, cfg.get("nth", 0))
            typed.append(name)
    for selector in rc.get("choose") or []:
        tick(page, selector)
    for selector in rc.get("consents") or []:
        if not tick(page, selector):
            raise RuntimeError(f"consent did not stick: {selector}")
    return typed


def register_form(page, site_cfg: dict, webinar: Webinar, profile: Profile, dry_run: bool,
                  timeout: int = 20000) -> bool:
    """Open the sign-up form of one webinar, fill it, and (unless dry_run) submit it."""
    rc = site_cfg.get("register") or {}
    missing = profile.missing(rc.get("required") or [])
    if missing:
        log.warning("[%s] profile lacks %s — not registering %s", webinar.source, ", ".join(missing), webinar.title)
        return False
    target = webinar.register_url or webinar.url
    messages: list[str] = []

    def on_dialog(dialog):  # alert()/confirm(): remember the text, answer yes
        messages.append(dialog.message)
        dialog.accept()

    page.on("dialog", on_dialog)
    replies: list[str] = []

    def on_response(resp):  # the site's answer to the submit (status + a short body)
        if resp.request.method == "POST":
            try:
                body = " ".join(resp.text().split())[:160]
            except Exception:
                body = ""
            for value in (getattr(profile, f.name) for f in fields(profile)):
                if value:  # logs are public: never echo the registrant's details back
                    body = body.replace(value, "***")
            replies.append(f"{resp.status} {body}")

    page.on("response", on_response)
    try:
        page.goto(target, wait_until="domcontentloaded", timeout=timeout)
        opener = rc.get("open_selector")
        if opener:
            if not page.query_selector(opener):
                log.info("[%s] no sign-up button on %s (closed or already registered)", webinar.source, target)
                return False
            page.click(opener, timeout=timeout)
        page.wait_for_selector(rc["form_selector"], state="visible", timeout=timeout)
        typed = fill_form(page, rc, profile)
        if dry_run:
            log.info("[dry-run] [%s] form filled (%s), consents ticked — not submitting: %s",
                     webinar.source, ", ".join(typed), webinar.title)
            return False
        if rc.get("submit_form"):  # sites whose button click is swallowed: submit the form itself
            page.locator(rc["form_selector"]).first.evaluate("f => f.requestSubmit()")
        else:
            page.click(rc["submit_selector"], timeout=timeout)
        try:
            page.wait_for_selector(rc["form_selector"], state="hidden", timeout=timeout)
        except Exception:
            pass
        page.wait_for_timeout(1500)
        messages.extend(replies)  # a site that answers by XHR only, without alert()
        shown = " / ".join(messages)
        closed = not page.is_visible(rc["form_selector"])
        if any(w in m for m in messages for w in rc.get("already_words", ())):
            log.info("[%s] already registered: %s (site said: %s)", webinar.source, webinar.title, shown)
            return True
        failed = any(w in m for m in messages for w in rc.get("failure_words", FAILURE_WORDS))
        if closed and not failed:
            log.info("[%s] registered: %s (site said: %s)", webinar.source, webinar.title, shown or "-")
            return True
        log.warning("[%s] sign-up not confirmed for %s (form closed=%s, site said: %s)",
                    webinar.source, webinar.title, closed, shown or "-")
        return False
    except Exception as e:
        log.warning("[%s] sign-up failed for %s: %s", webinar.source, target, e)
        return False
    finally:
        page.remove_listener("dialog", on_dialog)
        page.remove_listener("response", on_response)


def run(site_keys: list[str] | None = None, dry_run: bool = False,
        webinar_ids: list[str] | None = None, force_enable: bool = False, limit: int | None = None) -> int:
    """Register for upcoming, not-yet-registered webinars on enabled sites."""
    sites = load_sites()
    webinars = storage.load_webinars()
    by_id = {w.id: w for w in webinars}
    upcoming = [w for w in webinars if storage.is_upcoming(w)]

    keys = site_keys or list(sites.keys())
    changed = 0

    with Browser(headless=True) as browser:
        for key in keys:
            cfg = sites.get(key)
            if not cfg:
                continue
            rc = cfg.get("register") or {}
            if not (rc.get("enabled") or (force_enable and site_keys)):
                log.info("[%s] registration disabled — skipping", key)
                continue
            if rc.get("mode") == "form":
                changed += _run_form_site(browser, key, cfg, upcoming, by_id, dry_run, webinar_ids, limit)
                continue
            user, password = site_credentials(key)
            if not (user and password):
                log.info("[%s] no credentials — skipping", key)
                continue

            targets = [w for w in upcoming if w.source == key and not w.registered]
            if webinar_ids:
                targets = [w for w in targets if w.id in webinar_ids]
            if not targets:
                log.info("[%s] nothing to register", key)
                continue

            with browser.page() as page:
                if not login(page, cfg, user, password):
                    continue
                for wb in targets:
                    if register_one(page, cfg, wb, dry_run=dry_run):
                        by_id[wb.id].registered = True
                        changed += 1

    if changed and not dry_run:
        storage.save_webinars(list(by_id.values()))
        log.info("updated %d webinars as registered", changed)
    return changed


def _run_form_site(browser, key, cfg, upcoming, by_id, dry_run, webinar_ids, limit) -> int:
    profile = load_profile()
    if not profile:
        log.info("[%s] no registrant profile (REGISTRANT_PROFILE_YAML / config/profile.yaml) — skipping", key)
        return 0
    targets = [w for w in upcoming if w.source == key and not w.registered]
    if webinar_ids:
        targets = [w for w in targets if w.id in webinar_ids]
    if limit:
        targets = targets[:limit]
    if not targets:
        log.info("[%s] nothing to register", key)
        return 0
    done = 0
    for wb in targets:
        with browser.page() as page:  # a fresh page per webinar: no state carried over
            if register_form(page, cfg, wb, profile, dry_run=dry_run):
                by_id[wb.id].registered = True
                done += 1
    return done


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Auto-register for webinars")
    p.add_argument("--site", action="append", help="limit to site key(s)")
    p.add_argument("--dry-run", action="store_true", help="walk flow without submitting")
    p.add_argument("--webinar", action="append", help="only this webinar id (repeatable)")
    p.add_argument("--limit", type=int, help="register at most N webinars per site")
    p.add_argument("--enable", action="store_true",
                   help="one-off: treat the --site sites as enabled although sites.yaml says false")
    p.add_argument("-v", "--verbose", action="store_true")
    args = p.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )
    run(site_keys=args.site, dry_run=args.dry_run, webinar_ids=args.webinar,
        force_enable=args.enable, limit=args.limit)
    return 0


if __name__ == "__main__":
    sys.exit(main())
