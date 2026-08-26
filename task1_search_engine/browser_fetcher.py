r"""
Browser-based page fetcher for the PurePortal crawler -- implemented with
Selenium WebDriver, driving your system's already-installed Google Chrome
directly (Selenium 4+ auto-manages the matching driver binary itself, no
separate browser download step needed, unlike Playwright's
`playwright install chromium`).

WHY A REAL BROWSER AT ALL: pureportal.coventry.ac.uk sits behind Cloudflare,
which can show a JavaScript "Performing security verification" / "Verify you
are human" challenge page instead of the real content. A plain
`requests.get()` can never get past this -- it doesn't execute JavaScript, so
Cloudflare never sees the browser-fingerprint signals it's checking for, and
*always* shows the challenge to it.

HONEST NOTE ON THE AUTOMATION BANNER: when Selenium *launches* Chrome itself
(headless or headed), ChromeDriver adds an `--enable-automation` flag by
default -- this is literally where the "Chrome is being controlled by
automated test software" banner originated, and Cloudflare specifically
watches for it. So a Selenium-launched browser is no more likely to pass an
interactive challenge than a Playwright-launched one was; switching library
alone doesn't change that. What Selenium *does* fix is a separate problem:
if Playwright's own downloaded Chromium binary failed to launch on your
machine at all, Selenium instead drives your real, already-working Google
Chrome install directly.

The one approach that reliably avoids the automation banner is ATTACH_MODE
below: attaching to an ordinary Chrome window YOU launch yourself from a
terminal (no --enable-automation flag involved at all), rather than having
this script launch a new, automatically-flagged one.

This module deliberately never tries to auto-click or auto-solve a captcha
programmatically -- that would be circumventing the target site's explicit
bot-protection measure, which we don't do. It only waits for Cloudflare's
own automatic verification to complete (which is designed to pass real
browsers transparently), or lets a human complete it manually.

ATTACH_MODE (recommended if headless/headed launch keeps looping):
    1. Fully quit Chrome first (Cmd+Q), then start a fresh, ordinary Chrome
       process with remote debugging enabled (a separate, empty profile so
       it doesn't touch your normal Chrome data):

        /Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome \
            --remote-debugging-port=9222 \
            --user-data-dir="$HOME/chct_chrome_profile"

    2. In that Chrome window, visit the CHCT publications page yourself and
       tick "Verify you are human" like any normal visitor -- there's no
       automation flag here, so Cloudflare should treat it exactly like any
       other browser.
    3. Leave that Chrome window open, then run:

        python -m task1_search_engine.run_crawler_once --attach

       The crawler connects to your already-open, already-verified Chrome
       and reads pages through it -- it never launches its own (flagged)
       browser process at all in this mode.
"""
import logging
import time
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException

from .config import USER_AGENT

logger = logging.getLogger("browser_fetcher")

# Persistent Chrome profile directory -- cookies/local-storage saved here
# survive between separate `python -m task1_search_engine.run_crawler_once`
# invocations (in launched, non-attach mode), so a Cloudflare clearance
# cookie earned once doesn't have to be re-earned on every single run.
PROFILE_DIR = Path(__file__).resolve().parent / ".browser_profile"
PROFILE_DIR.mkdir(exist_ok=True)

# Text/markup fragments that reliably indicate a Cloudflare (or similar)
# bot-check page rather than real PurePortal content.
_CHALLENGE_MARKERS = [
    "performing security verification",
    "verify you are human",
    "checking your browser",
    "just a moment",
    "cf-turnstile",
    "cf-chl",
    "attention required! | cloudflare",
    "enable javascript and cookies to continue",
]

MAX_AUTO_WAIT_ATTEMPTS = 4          # how many times to wait-and-recheck in headless mode
AUTO_WAIT_SECONDS = 6                # wait between rechecks (managed challenges usually
                                      # clear within a few seconds for a real browser)
HEADED_MANUAL_TIMEOUT_SECONDS = 180  # how long we'll wait for a human to tick the box


class ChallengeBlockedError(RuntimeError):
    """Raised when a Cloudflare (or similar) challenge could not be cleared."""
    pass


def is_challenge_page(html: str) -> bool:
    lowered = (html or "").lower()
    return any(marker in lowered for marker in _CHALLENGE_MARKERS)


class BrowserFetcher:
    """
    Wraps a single Selenium Chrome session for the whole crawl run. Use as a
    context manager:

        with BrowserFetcher(headless=True) as fetcher:
            html = fetcher.get_html("https://pureportal.coventry.ac.uk/...")

    Pass attach_debugger_address (e.g. "127.0.0.1:9222") to instead attach to
    an already-running, ordinary Chrome window (started with
    --remote-debugging-port) rather than launching a new one -- see
    ATTACH_MODE in this file's module docstring.
    """

    def __init__(self, headless: bool = True, attach_debugger_address: str | None = None):
        self.headless = headless
        self.attach_debugger_address = attach_debugger_address
        self.driver = None

    def __enter__(self):
        options = Options()

        if self.attach_debugger_address:
            logger.info("Attaching to existing Chrome at %s ...", self.attach_debugger_address)
            options.debugger_address = self.attach_debugger_address
        else:
            if self.headless:
                options.add_argument("--headless=new")
                options.add_argument(f"user-agent={USER_AGENT}")
            options.add_argument("--disable-gpu")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument(f"--user-data-dir={PROFILE_DIR}")
            options.add_argument("--window-size=1366,900")

        self.driver = webdriver.Chrome(options=options)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.attach_debugger_address:
            # Don't quit the user's real, manually-launched Chrome window --
            # Selenium's attach mode doesn't own that process's lifecycle,
            # so simply drop our reference to it.
            return
        try:
            if self.driver is not None:
                self.driver.quit()
        except Exception:
            pass

    def _safe_page_source(self) -> str:
        """
        driver.page_source should always return a string, but can transiently
        return None/empty during a redirect (e.g. right as Cloudflare
        forwards the browser on after a challenge clears) or raise if the
        page is mid-navigation. This retries briefly rather than ever
        propagating None to the caller, which previously crashed downstream
        BeautifulSoup parsing with a confusing TypeError.
        """
        for _ in range(3):
            try:
                html = self.driver.page_source
            except WebDriverException:
                html = None
            if html:
                return html
            time.sleep(1)
        return ""

    def get_html(self, url: str) -> str:
        """
        Navigates to `url` and returns the fully-rendered HTML, transparently
        waiting out Cloudflare's automatic verification if it appears.

        Raises ChallengeBlockedError if the challenge could not be cleared
        (e.g. an interactive challenge appeared while running headless with
        nobody available to solve it).
        """
        self.driver.get(url)
        try:
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
        except TimeoutException:
            pass
        time.sleep(1.2)  # let inline JS finish running
        html = self._safe_page_source()

        if html and not is_challenge_page(html):
            return html

        logger.info("Cloudflare challenge detected on %s — waiting for it to clear...", url)

        # Only auto-wait in fully headless, launched mode. Attach mode always
        # falls through to the "wait for a human" branch, since a human is
        # presumably at that Chrome window already.
        if self.headless and not self.attach_debugger_address:
            for attempt in range(1, MAX_AUTO_WAIT_ATTEMPTS + 1):
                time.sleep(AUTO_WAIT_SECONDS)
                html = self._safe_page_source()
                if html and not is_challenge_page(html):
                    logger.info("Challenge cleared automatically after %d wait(s).", attempt)
                    return html
                logger.info("Still challenged (attempt %d/%d)...",
                            attempt, MAX_AUTO_WAIT_ATTEMPTS)

            raise ChallengeBlockedError(
                f"Cloudflare is showing an interactive challenge for {url} that did not "
                f"clear automatically. Run the crawler once in headed mode so you can "
                f"solve it by hand (the session will then be reused by future automated "
                f"runs):\n\n"
                f"    python -m task1_search_engine.run_crawler_once --headed\n"
            )
        else:
            logger.info(
                "A browser window is open. Please tick 'Verify you are human' "
                "if prompted — the crawl will continue automatically once it clears "
                "(waiting up to %d seconds)...", HEADED_MANUAL_TIMEOUT_SECONDS
            )
            waited = 0
            poll_interval = 2
            while waited < HEADED_MANUAL_TIMEOUT_SECONDS:
                time.sleep(poll_interval)
                waited += poll_interval
                html = self._safe_page_source()
                if html and not is_challenge_page(html):
                    logger.info("Challenge cleared. Continuing crawl — this "
                                "verified session will be reused next time too.")
                    return html

            raise ChallengeBlockedError(
                f"Timed out waiting for the Cloudflare challenge on {url} to be "
                f"solved manually. Please re-run and complete the check promptly."
            )
