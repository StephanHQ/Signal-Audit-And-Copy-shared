#!/usr/bin/env python3
"""Fetch new Börsenbrief lessons with nobody at the keyboard, in a browser that stays logged in.

Once, and again whenever the site has logged it out:
    .venv/bin/python -I sources/homm/auto_capture.py --login [--url COURSE_LINK]
opens a Chrome window with this project's own browser profile (data/homm/browser/, git-ignored, so it is not
your everyday Chrome). If your e-mail and password are in the project's .env or the Mac's Keychain (README), it
fills them in; you click "Anmelden" yourself. Without that, you type them. The window closes by itself once the course menu
shows. The password stays in the Keychain and goes only to the site; what this folder keeps is the site's login
cookie, as any browser does. The course link is kept in data/homm/course_url.txt (it carries your course
session, so it stays out of git). Unattended runs never read the password: they only use the saved login.

After that, as often as you like:
    .venv/bin/python -I sources/homm/auto_capture.py [--show]
opens the course in that profile without a window (--show: with one), runs capture.js in the page (the same
file you would paste into the console), and saves what it downloads straight into the backup:
    BB_YYYY-MM.pdf -> data/homm/raw/ausgaben/        BBU_capture_<time>.json -> data/homm/raw/updates/erfassungen/
    BBA_*          -> data/homm/raw/updates/anhaenge/ BBS_* / BBE_*            -> data/homm/raw/studien/
It captures every lesson above the newest one already saved (last_saved.json next to the captures) and then
moves that marker up, but only for a menu category in which nothing failed, so a failed lesson is tried again.

Exit codes: 0 done or nothing new, 2 logged out (run --login), 1 anything else.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/homm/raw"
PROFILE = ROOT / "data/homm/browser"
URL_FILE = ROOT / "data/homm/course_url.txt"
STATE = RAW / "updates/erfassungen/last_saved.json"
CAPTURE_JS = Path(__file__).with_name("capture.js")
# Temporary files of the browser and of Playwright (a download sits there until it is saved) stay on the SSD:
# the Mac's own disk is nearly full.
TMP = ROOT / "data/tmp"
# The newest lessons in the backup before this runner existed (the same as LAST_SAVED in capture.js).
SEED = {"Börsenbrief Updates": "30.10.2026 | Portfolio Update", "Börsenbriefe": "Ausgabe Oktober 2026"}
MENU = "#lessons-menu-list .category-wrap"
# The site's cookies, kept between runs (see restore_cookies). Readable only by the Mac's user; values never printed.
COOKIES = PROFILE / "site_cookies.json"
SITE = ("homm-longshort.com", "myablefy.com", "ablefy")
# Where --login finds e-mail and password: the project's .env first, then this Keychain item (README).
ENV_FILE = ROOT / ".env"
KEYCHAIN_SERVICE = "boersenbrief-homm-longshort"


def destination(name: str) -> Path:
    if name.startswith("BB_20"):
        return RAW / "ausgaben"
    if name.startswith("BBU_capture_"):
        return RAW / "updates/erfassungen"
    if name.startswith("BBA_"):
        return RAW / "updates/anhaenge"
    return RAW / "studien"


def open_profile(p, headless: bool):
    PROFILE.mkdir(parents=True, exist_ok=True)
    # channel="chrome": the Google Chrome already on this Mac, so no separate browser has to be downloaded.
    ctx = p.chromium.launch_persistent_context(str(PROFILE), channel="chrome", headless=headless,
                                               accept_downloads=True, downloads_path=str(TMP / "downloads"),
                                               viewport={"width": 1400, "height": 900})
    restore_cookies(ctx)
    return ctx


def site_cookies(ctx) -> list[dict]:
    return [c for c in ctx.cookies() if any(s in c["domain"] for s in SITE)]


def keep_cookies(ctx) -> None:
    """Save the site's cookies after a run that was logged in (a site may renew its login cookie on each visit)."""
    fd = os.open(COOKIES, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    os.fchmod(fd, 0o600)  # also when the file was there before with other rights
    with os.fdopen(fd, "w") as f:
        json.dump(site_cookies(ctx), f)


def restore_cookies(ctx) -> None:
    """Put back saved cookies the profile lost. Chrome drops cookies meant to last "until the browser closes" when
    it shuts down, so a login kept in such a cookie would be gone at the next run without this."""
    if not COOKIES.exists():
        return
    have = {(c["name"], c["domain"], c["path"]) for c in ctx.cookies()}
    now = time.time()
    for c in json.loads(COOKIES.read_text()):
        if (c["name"], c["domain"], c["path"]) in have or (c.get("expires", -1) != -1 and c["expires"] < now):
            continue
        try:
            ctx.add_cookies([c])
        except Exception:  # a cookie the browser will not take back; the others still count
            pass


def logged_in_without_window(url: str) -> bool:
    from playwright.sync_api import TimeoutError as PWTimeout
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        ctx = open_profile(p, headless=True)
        page = ctx.new_page()
        page.goto(url, wait_until="domcontentloaded")
        try:
            page.wait_for_selector(MENU, timeout=60_000)
            keep_cookies(ctx)
            return True
        except PWTimeout:
            return False
        finally:
            ctx.close()


def course_url(given: str | None) -> str:
    if given:
        URL_FILE.parent.mkdir(parents=True, exist_ok=True)
        URL_FILE.write_text(given.strip() + "\n")
        return given.strip()
    if URL_FILE.exists():
        return URL_FILE.read_text().strip()
    sys.exit("No course link yet: run once with --login --url <the course link from Chrome's address bar>.")


def env_login(path: Path = ENV_FILE) -> tuple[str, str] | None:
    """BOERSENBRIEF_EMAIL and BOERSENBRIEF_PASSWORD from the project's .env (git-ignored), or None if either is
    empty. The same rules as the Keychain: only --login reads them, they are never printed or written anywhere."""
    if not path.exists():
        return None
    values = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip().removeprefix("export ").strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key] = value
    email, password = values.get("BOERSENBRIEF_EMAIL", ""), values.get("BOERSENBRIEF_PASSWORD", "")
    return (email, password) if email and password else None


def saved_login(service: str = KEYCHAIN_SERVICE, keychain: str | None = None) -> tuple[str, str] | None:
    """The e-mail and password saved in the Mac's Keychain, or None.

    Only --login reads this, and you start that yourself. The values stay in memory just long enough to fill the
    form; they are never printed, logged or written to a file. `keychain`: another keychain file (for the tests).
    """
    where = [keychain] if keychain else []
    try:
        meta = subprocess.run(["security", "find-generic-password", "-s", service, *where],
                              capture_output=True, text=True, timeout=20)
        if meta.returncode != 0:
            return None
        acct = re.search(r'"acct"<blob>="([^"]+)"', meta.stdout)
        pw = subprocess.run(["security", "find-generic-password", "-s", service, "-w", *where],
                            capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if not acct or pw.returncode != 0 or not pw.stdout.strip():
        return None
    return acct.group(1), pw.stdout.rstrip("\n")


def fill_login(page, email: str, password: str) -> bool:
    """Fill e-mail and password into the site's sign-in form and leave the click on "Anmelden" to you.
    False when no sign-in form shows (already logged in, or another page)."""
    from playwright.sync_api import TimeoutError as PWTimeout
    try:
        page.wait_for_selector(f"input[type=password], {MENU}", timeout=30_000)
    except PWTimeout:
        return False
    if page.locator("input[type=password]").count() == 0:
        return False
    page.fill("input[type=email]", email)
    page.fill("input[type=password]", password)
    return True


def menu_shows(context) -> bool:
    return any(pg.locator(MENU).count() > 0 for pg in context.pages)


def login(url: str) -> int:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        ctx = open_profile(p, headless=False)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto(url, wait_until="domcontentloaded")
        before = {(c["name"], c["domain"]): (c["expires"], c["value"]) for c in site_cookies(ctx)}
        creds, source = env_login(), ".env"
        if creds is None:
            creds, source = saved_login(), "Keychain"
        had_creds = creds is not None
        filled = had_creds and fill_login(page, *creds)
        creds = None
        if filled:
            print(f'E-mail and password are filled in from the {source}: click "Anmelden" in the window.')
        else:
            print("Log in in the Chrome window that opened." + ("" if had_creds else
                  " (To have e-mail and password filled in, put them in .env or the Keychain once: see README.)"))
        print("If the site then shows another page, open the course link there once. The window closes by itself "
              "when the course menu shows (waits up to 15 minutes).")
        end = time.time() + 900
        ok = False
        while time.time() < end and not ok:
            try:
                ok = menu_shows(ctx)
            except Exception:  # a page navigating while it is checked
                pass
            if not ok:
                time.sleep(2)
        if not ok:
            ctx.close()
            print("No course menu within 15 minutes; nothing saved.")
            return 1
        time.sleep(2)
        # What the login set, and how long the site means it to last (names and dates only, never the values).
        print("Logged in. Cookies the login set or renewed:")
        for c in site_cookies(ctx):
            if before.get((c["name"], c["domain"])) != (c["expires"], c["value"]):
                until = "until the browser closes (kept by this script)" if c["expires"] == -1 else \
                    time.strftime("%d.%m.%Y %H:%M", time.localtime(c["expires"]))
                print(f"  {c['name']} ({c['domain']}): {until}")
        keep_cookies(ctx)
        ctx.close()
    if logged_in_without_window(url):
        print("Checked: the saved login works without a window. Updates can run on their own now.")
        return 0
    print("The login did not hold after the window closed; the unattended runs would be logged out.")
    return 1


def capture(url: str, headless: bool) -> int:
    from playwright.sync_api import TimeoutError as PWTimeout
    from playwright.sync_api import sync_playwright
    since = json.loads(STATE.read_text()) if STATE.exists() else dict(SEED)
    label = time.strftime("%Y%m%d-%H%M")
    # capture.js without its leading comment, as one expression the page can evaluate and await.
    js = CAPTURE_JS.read_text()
    js = js[js.index("(async () => {"):].rstrip().rstrip(";")
    downloads = []
    with sync_playwright() as p:
        ctx = open_profile(p, headless)
        page = ctx.new_page()
        page.on("download", downloads.append)
        page.goto(url, wait_until="domcontentloaded")
        try:
            page.wait_for_selector(MENU, timeout=60_000)
        except PWTimeout:
            ctx.close()
            print("Logged out: the course menu did not show. Run: .venv/bin/python -I sources/homm/auto_capture.py --login")
            return 2
        keep_cookies(ctx)
        page.evaluate("([since, label]) => { window.__capSince = since; window.__capLabel = label; }", [since, label])
        result = page.evaluate("async () => await " + js)
        cap = page.evaluate("() => window.__cap ? {rows: window.__cap.rows.map(r => ({category: r.category, "
                            "index: r.index, name: r.name})), found: window.__cap.found, errors: window.__cap.errors, "
                            "flagged: window.__cap.flagged} : null")
        page.wait_for_timeout(3000)  # the last file the page handed over
        saved = []
        for d in downloads:  # in order, so the last copy of the capture file (the complete one) wins
            name = re.sub(r" \(\d+\)(\.\w+)$", r"\1", d.suggested_filename)
            target = destination(name) / name
            target.parent.mkdir(parents=True, exist_ok=True)
            d.save_as(target)
            if name not in saved:
                saved.append(name)
        ctx.close()

    if cap is None:  # nothing new, or the newest saved lesson is not in the menu
        for cat, what in (result or {}).items():
            print(f"{cat}: {'nothing new' if what == [] else what}")
        problems = [w for w in (result or {}).values() if isinstance(w, str)]
        return 1 if problems else 0
    print(result)
    for cat, what in cap["found"].items():
        print(f"  {cat}: " + (f"{len(what)} new" if isinstance(what, list) else what))
    for f in saved:
        print("  saved", f)
    failed = {e.get("category") for e in cap["errors"]} | ({None} if any("category" not in e for e in cap["errors"]) else set())
    for e in cap["errors"]:
        print("  error:", e)
    for f in cap["flagged"]:
        print("  check:", f)
    newest = dict(since)
    for cat in since:
        rows = [r for r in cap["rows"] if r["category"] == cat]
        if rows and cat not in failed and None not in failed:
            newest[cat] = min(rows, key=lambda r: r["index"])["name"]
    if newest != since:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps(newest, ensure_ascii=False, indent=1) + "\n")
        print("newest saved now:", newest)
    return 0 if not cap["errors"] else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--login", action="store_true", help="open a window to log in once")
    ap.add_argument("--url", help="the course link (kept for later runs)")
    ap.add_argument("--show", action="store_true", help="capture with a visible window")
    a = ap.parse_args()
    (TMP / "downloads").mkdir(parents=True, exist_ok=True)
    os.environ["TMPDIR"] = str(TMP)  # inherited by Playwright's driver and the browser it starts
    url = course_url(a.url)
    return login(url) if a.login else capture(url, headless=not a.show)


if __name__ == "__main__":
    sys.exit(main())
