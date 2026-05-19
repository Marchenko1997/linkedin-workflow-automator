import random
import time
from typing import Optional

from playwright._impl._errors import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeout

from config import PEOPLE_SEARCH_MAX_PAGES

MAX_GOTO_RETRIES = 3
GOTO_RETRY_DELAY = 4.0  # seconds between retries
from locators.linkedin_locators import LIKE_BUTTON_IN_MAIN
from locators.linkedin_locators import PEOPLE_PROFILE_SELECTOR


class Navigator:
    """Owns URL navigation, feed hydration checks, and scroll.

    Actions never touch page.goto or keyboard.press directly — they go through
    here so recycle-safe navigation is centralised in one place.
    """

    def __init__(self, session):
        self.session = session

    def goto_variant(self, variant: dict) -> bool:
        """Navigate to variant URL and wait for its result selector.

        Retries up to MAX_GOTO_RETRIES times on transient network errors
        (net::ERR_NETWORK_CHANGED, connection reset, timeout, etc).
        Returns False after all retries are exhausted.
        """
        url = variant["url"]
        last_error = None

        for attempt in range(1, MAX_GOTO_RETRIES + 1):
            try:
                self.session.assert_page_usable()
                self.session.page.goto(url, wait_until="domcontentloaded", timeout=30000)
                try:
                    self.session.page.wait_for_selector(
                        variant["selector"], timeout=20000, state="attached"
                    )
                    print("[NAV] content-ready primary selector matched")
                    time.sleep(random.uniform(2, 4))
                    return True
                except PlaywrightTimeout:
                    self._log_page_diagnostics()
                    if self._content_ready_fallback():
                        time.sleep(random.uniform(2, 4))
                        return True
                    raise
            except (PlaywrightTimeout, PlaywrightError) as e:
                last_error = e
                print(
                    f"  [WARN] goto_variant attempt {attempt}/{MAX_GOTO_RETRIES} failed:"
                    f" {type(e).__name__}: {e}"
                )
                if attempt < MAX_GOTO_RETRIES:
                    time.sleep(GOTO_RETRY_DELAY)
                    try:
                        self.session.assert_page_usable()
                    except RuntimeError:
                        raise

        print(f"  [ERROR] goto_variant failed after {MAX_GOTO_RETRIES} attempts: {last_error}")
        return False

    def _log_page_diagnostics(self) -> None:
        """Log current page state to help diagnose selector failures."""
        try:
            print(f"[DEBUG] current url={self.session.page.url}")
        except Exception:
            print("[DEBUG] current url=unavailable")
        try:
            print(f"[DEBUG] page title={self.session.page.title()}")
        except Exception:
            print("[DEBUG] page title=unavailable")
        try:
            btns = self.session.page.query_selector_all("xpath=//main//button")
            print(f"[DEBUG] main buttons count={len(btns)}")
            labels = []
            for btn in btns[:5]:
                try:
                    lbl = btn.get_attribute("aria-label")
                    if lbl:
                        labels.append(lbl)
                except Exception:
                    pass
            print(f"[DEBUG] button aria-label samples={labels}")
        except Exception as e:
            print(f"[DEBUG] button probe error: {e}")

    def _content_ready_fallback(self) -> bool:
        """Fallback readiness probe for content-search pages only.

        Only used when the primary page-ready selector times out. Never
        replaces or modifies the action XPath selectors.
        """
        try:
            current_url = self.session.page.url
            if "/search/results/content" not in current_url:
                print(f"[NAV] fallback rejected: not a content page url={current_url}")
                return False
            if not self.session.page.query_selector("main"):
                print("[NAV] fallback rejected: main element not found")
                return False
            btns = self.session.page.query_selector_all("xpath=//main//button")
            containers = self.session.page.query_selector_all(
                "[data-urn], .update-components-actor__container, .feed-shared-update-v2"
            )
            if btns or containers:
                print(f"[NAV] content-ready fallback used url={current_url}")
                return True
            print(f"[NAV] fallback rejected: no buttons or feed containers url={current_url}")
            return False
        except Exception as e:
            print(f"[NAV] fallback probe error: {e}")
            return False

    def goto_url(self, url: str) -> bool:
        """Navigate to a plain URL after a page or context recycle.

        Retries up to MAX_GOTO_RETRIES times on transient network errors.
        Returns False after all retries are exhausted.
        """
        last_error = None

        for attempt in range(1, MAX_GOTO_RETRIES + 1):
            try:
                self.session.assert_page_usable()
                self.session.page.goto(url, wait_until="domcontentloaded", timeout=30000)
                time.sleep(random.uniform(3, 5))
                return True
            except (PlaywrightTimeout, PlaywrightError) as e:
                last_error = e
                print(
                    f"  [WARN] goto_url attempt {attempt}/{MAX_GOTO_RETRIES} failed:"
                    f" {type(e).__name__}: {e}"
                )
                if attempt < MAX_GOTO_RETRIES:
                    time.sleep(GOTO_RETRY_DELAY)
                    try:
                        self.session.assert_page_usable()
                    except RuntimeError:
                        raise

        print(f"  [STUCK] goto_url failed after {MAX_GOTO_RETRIES} attempts: {last_error}")
        return False

    def ensure_feed_ready(self) -> None:
        """Assert page is alive and DOM content has loaded."""
        self.session.assert_page_usable()
        try:
            state = self.session.page.evaluate("() => document.readyState")
            if state == "loading":
                self.session.page.wait_for_load_state("domcontentloaded", timeout=10000)
        except Exception:
            pass

    def restore_after_recycle(
        self, restore_state=None, variant: Optional[dict] = None
    ) -> bool:
        """Ensure feed is ready after a context recycle.

        If a variant is given, navigates via goto_variant (which also waits for
        the feed selector). Otherwise falls back to a plain goto_url using
        restore_state.url. Session.recycle() already restored the raw URL;
        this layer adds the selector wait / hydration confirmation.
        """
        if variant:
            return self.goto_variant(variant)
        if restore_state and restore_state.url:
            return self.goto_url(restore_state.url)
        return True

    def likes_variant(self, query: str) -> list[dict]:
        """Single newest-first variant for likes (per user policy)."""
        base = "https://www.linkedin.com/search/results/content"
        kw = query.replace(" ", "%20")
        return [
            {
                "url": f"{base}/?keywords={kw}&sortBy=date_posted",
                "selector": LIKE_BUTTON_IN_MAIN,
                "label": "content date_posted/newest",
            }
        ]

    def content_variants(self, query: str) -> list[dict]:
        """URL-variant queue for content-search harvesting (follows)."""
        base = "https://www.linkedin.com/search/results/content"
        kw = query.replace(" ", "%20")
        sel = LIKE_BUTTON_IN_MAIN
        return [
            {
                "url": f"{base}/?keywords={kw}&sortBy=date_posted&datePosted=%22past-24h%22",
                "selector": sel,
                "label": "content date_posted/past-24h",
            },
            {
                "url": f"{base}/?keywords={kw}&sortBy=date_posted&datePosted=%22past-week%22",
                "selector": sel,
                "label": "content date_posted/past-week",
            },
            {
                "url": f"{base}/?keywords={kw}&sortBy=date_posted",
                "selector": sel,
                "label": "content date_posted/all",
            },
            {
                "url": f"{base}/?keywords={kw}&sortBy=relevance",
                "selector": sel,
                "label": "content relevance",
            },
            {
                "url": f"{base}/?keywords={kw}&sortBy=relevance&datePosted=%22past-month%22",
                "selector": sel,
                "label": "content relevance/past-month",
            },
        ]

    def people_variants(
        self, query: str, max_pages: int = PEOPLE_SEARCH_MAX_PAGES
    ) -> list[dict]:
        """URL-variant queue for paginated people-search."""
        encoded = query.replace(" ", "+")
        base = "https://www.linkedin.com/search/results/people"
        sel = PEOPLE_PROFILE_SELECTOR
        return [
            {
                "url": f"{base}/?keywords={encoded}&origin=SWITCH_SEARCH_VERTICAL&page={p}",
                "selector": sel,
                "label": f"people page={p}",
            }
            for p in range(1, max_pages + 1)
        ]

    def scroll_feed(self) -> None:
        """Scroll with keyboard.End, falling back to JS eval on failure."""
        self.session.assert_page_usable()
        try:
            self.session.page.keyboard.press("End")
            print("  [SCROLL] END")
            time.sleep(random.uniform(2, 4))
            return
        except Exception as e:
            print(f"[SCROLL] event=keyboard_failed error={e!r}")

        self.session.assert_page_usable()
        try:
            self.session.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            print("  [SCROLL] JS eval fallback")
            time.sleep(random.uniform(2, 4))
        except Exception as e:
            print(f"[SCROLL] event=eval_failed error={e!r}")
            raise
