"""The login fill-in of auto_capture.py, with made-up values only: a local test page and a throwaway keychain
file. Nothing here touches the real site, the real login or the Mac's own Keychain."""
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sources/homm"))
import auto_capture as ac  # noqa: E402

FORM = """<form onsubmit="window.__sent = true; return false">
<input type="email" name="E-Mail"><input type="password" name="Passwort">
<button type="submit" onclick="window.__clicked = true">Anmelden</button></form>"""
MENU_PAGE = '<div id="lessons-menu-list"><div class="category-wrap"><div>Börsenbriefe</div></div></div>'
mac_only = pytest.mark.skipif(sys.platform != "darwin", reason="the Keychain is macOS only")


@mac_only
def test_missing_keychain_item_gives_none():
    assert ac.saved_login("signal-copier-test-" + uuid.uuid4().hex) is None


@mac_only
def test_saved_login_reads_email_and_password(tmp_path):
    kc, kc_pw, svc = str(tmp_path / "test.keychain-db"), uuid.uuid4().hex, "signal-copier-test"
    run = lambda *a: subprocess.run(["security", *a], check=True, capture_output=True, timeout=30)  # noqa: E731
    run("create-keychain", "-p", kc_pw, kc)
    try:
        run("unlock-keychain", "-p", kc_pw, kc)
        run("add-generic-password", "-s", svc, "-a", "test@example.test", "-w", "made-up-test-value", kc)
        assert ac.saved_login(svc, keychain=kc) == ("test@example.test", "made-up-test-value")
    finally:
        subprocess.run(["security", "delete-keychain", kc], capture_output=True, timeout=30)


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch(channel="chrome", headless=True)
        except Exception as e:  # no Chrome on this machine
            pytest.skip(f"Chrome not available: {e}")
        yield b
        b.close()


def test_fill_login_fills_both_fields_and_leaves_the_click(browser):
    page = browser.new_page()
    page.set_content(FORM)
    assert ac.fill_login(page, "test@example.test", "made-up-test-value") is True
    assert page.input_value("input[type=email]") == "test@example.test"
    assert page.input_value("input[type=password]") == "made-up-test-value"
    assert page.evaluate("() => !window.__clicked && !window.__sent")  # "Anmelden" stays for the user
    page.close()


def test_fill_login_does_nothing_when_already_logged_in(browser):
    page = browser.new_page()
    page.set_content(MENU_PAGE)
    assert ac.fill_login(page, "test@example.test", "made-up-test-value") is False
    page.close()


def test_env_login_reads_both_values_as_written(tmp_path):
    env = tmp_path / ".env"
    env.write_text("# comment\nBOERSENBRIEF_EMAIL=test@example.test\nBOERSENBRIEF_PASSWORD=made#up%value=1\n")
    assert ac.env_login(env) == ("test@example.test", "made#up%value=1")
    env.write_text("export BOERSENBRIEF_EMAIL='test@example.test'\nBOERSENBRIEF_PASSWORD=\"made up\"\n")
    assert ac.env_login(env) == ("test@example.test", "made up")


def test_env_login_none_while_a_value_is_empty(tmp_path):
    env = tmp_path / ".env"
    env.write_text("BOERSENBRIEF_EMAIL=test@example.test\nBOERSENBRIEF_PASSWORD=\n")
    assert ac.env_login(env) is None
    assert ac.env_login(tmp_path / "missing.env") is None
