"""Meta-first account creation via a real browser (Lab, manual assist).

Why a browser: the meta.ai registration flow (birthday, password,
username, OTP, CAPTCHA, selfie) has no documented HTTP protocol in our
research set. This module drives Chromium with Playwright and PAUSES for
the human at CAPTCHA/selfie checkpoints instead of solving them through
a third-party service. The generated Meta password is never saved;
Muse login afterwards uses an email OTP.
"""
import secrets
import string

from .client import LabError, log, random_dob


def _password():
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(16)) + "A1!"


def create_meta_account(email, otp_waiter, proxy=None, headless=False,
                        manual_wait_s=240):
    """Register one Meta account at meta.ai. Returns username or ''.

    otp_waiter(since_ts) -> 6-digit code from the mailbox.
    Human assists at CAPTCHA/selfie screens in the open browser window.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise LabError("playwright missing: py -m pip install playwright "
                       "and py -m playwright install chromium")
    import time
    dob = random_dob()
    year, month, day = dob.split("-")
    with sync_playwright() as p:
        launch = {"headless": headless}
        if proxy:
            launch["proxy"] = {"server": proxy}
        browser = p.chromium.launch(**launch)
        page = browser.new_page()
        try:
            log("[meta] open meta.ai")
            page.goto("https://www.meta.ai/", timeout=60000)
            page.get_by_text("Log in", exact=False).first.click(timeout=30000)
            for label in ("Use mobile number or email", "Continue with email",
                          "Use email"):
                try:
                    page.get_by_text(label, exact=False).first.click(timeout=5000)
                    break
                except Exception:
                    continue
            page.locator("input[type='email'], input[name*='email' i]").first.fill(email)
            page.keyboard.press("Enter")
            page.wait_for_timeout(3000)
            # Birthday + password form (field order varies by region).
            for sel, val in (("input[name*='month' i]", month),
                             ("input[name*='day' i]", day),
                             ("input[name*='year' i]", year),
                             ("input[type='password']", _password())):
                try:
                    page.locator(sel).first.fill(val, timeout=5000)
                except Exception:
                    log(f"[meta] field not found, fill by hand if shown: {sel}")
            for label in ("Confirm", "Continue", "Next", "Create account"):
                try:
                    page.get_by_role("button", name=label).first.click(timeout=5000)
                    break
                except Exception:
                    continue
            log("[meta] waiting OTP from mailbox")
            code = otp_waiter(time.time() - 120)
            page.locator("input[autocomplete='one-time-code'], "
                         "input[name*='code' i]").first.fill(code)
            page.keyboard.press("Enter")
            log("[meta] if CAPTCHA/selfie appears, complete it by hand "
                f"in the browser window (waiting up to {manual_wait_s}s)")
            deadline = time.time() + manual_wait_s
            username = ""
            while time.time() < deadline:
                page.wait_for_timeout(3000)
                text = page.inner_text("body")[:4000]
                if "Ask Meta AI" in text or "Message Meta AI" in text:
                    log("[meta] account created, meta.ai home reached")
                    break
            else:
                raise LabError("meta registration did not reach home screen; "
                               "record the screen shown in the Lab table")
            return username
        finally:
            browser.close()
