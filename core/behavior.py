import random
import time

from config import ALREADY_FOLLOWING_MARKERS
from config import RECYCLE_EVERY_N_ACTIONS
from locators.linkedin_locators import OPEN_DIALOG_SELECTOR
from locators.linkedin_locators import OVERLAY_CLOSE_BUTTON_SELECTOR
from playwright.sync_api import TimeoutError as PlaywrightTimeout

_UNREACTED_LABELS = ("нет реакции", "no reaction")


class BehaviorMixin:
    def _scroll(self):
        self.navigator.scroll_feed()

    def _dismiss_overlays(self):
        """Close LinkedIn overlays that can intercept pointer events.

        Handles modal dialogs (Escape + close button), the reactions picker
        popover (dismisses on outside-click, not Escape), and stuck tooltips.
        Cheap: <1s when nothing is open.
        """
        try:
            self.page.keyboard.press("Escape")
            time.sleep(0.15)

            self.page.keyboard.press("Escape")
            time.sleep(0.15)

            for d in self.page.query_selector_all(OPEN_DIALOG_SELECTOR):
                try:
                    close = d.query_selector(OVERLAY_CLOSE_BUTTON_SELECTOR)
                    if close:
                        close.click(timeout=1500)
                        time.sleep(0.15)
                except Exception:
                    continue

            try:
                self.page.mouse.move(5, 5)
            except Exception:
                pass
            time.sleep(0.2)
        except Exception as e:
            print(f"    [WARN] overlay sweep error: {e}")

    def _safe_click(self, btn, timeout_ms: int = 5000) -> bool:
        """Click with bounded timeout, overlay-sweep retry, and JS fallback.

        Returns True when a click was dispatched without exception. Callers
        that need post-click verification must check side effects themselves.
        """
        try:
            btn.click(timeout=timeout_ms)
            return True
        except PlaywrightTimeout:
            print("    [CLICK] timeout — sweeping overlays...")
        except Exception as e:
            print(f"    [CLICK] error: {e}")
            return False

        self._dismiss_overlays()

        try:
            btn.click(timeout=timeout_ms)
            return True
        except PlaywrightTimeout:
            print("    [CLICK] still blocked — falling back to JS click")
        except Exception as e:
            print(f"    [CLICK] retry error: {e}")
            return False

        try:
            btn.evaluate("el => el.click()")
            return True
        except Exception as e:
            print(f"    [CLICK] JS fallback failed: {e}")
            return False

    def _verify_like_click(self, btn, timeout_ms: int = 4000) -> bool:
        """Poll until the button's aria-label no longer shows the unreacted state.

        LinkedIn updates the aria-label (e.g. 'нет реакции' → 'Нравится')
        only after the like API call completes. Returns False if the label
        hasn't changed within the timeout — the click either didn't land or
        was intercepted by an overlay. Callers should treat False as a failed
        click: mark the post as skipped, dismiss overlays, and move on.
        """
        deadline = time.monotonic() + timeout_ms / 1000.0
        while time.monotonic() < deadline:
            try:
                label = (btn.get_attribute("aria-label") or "").lower()
                if not any(marker in label for marker in _UNREACTED_LABELS):
                    return True
            except Exception:
                return False
            time.sleep(0.1)
        return False

    def _post_key(self, btn) -> str:
        """Return a stable per-post identifier by walking up the button's DOM.

        Tries a broad set of LinkedIn URN attributes across feed, search-result,
        and content pages. Falls back to a nearby feed-update permalink if no
        URN attribute is found. Survives React re-renders because the post
        container attributes don't change when the like state flips.
        """
        try:
            value = btn.evaluate(
                """el => {
                    const attrs = [
                        'data-urn', 'data-id', 'data-entity-urn',
                        'data-update-urn', 'data-occludable-entity-urn',
                        'data-chameleon-result-urn', 'data-activity-urn',
                        'data-finite-scroll-id', 'componentkey'
                    ];
                    for (const attr of attrs) {
                        const node = el.closest('[' + attr + ']');
                        if (node) return node.getAttribute(attr);
                    }
                    // Fallback: nearest feed-update link (content search pages)
                    const scope = el.closest(
                        'article, li, .feed-shared-update-v2, .occludable-update'
                    );
                    if (scope) {
                        const a = scope.querySelector('a[href*="/feed/update/"]');
                        if (a) return a.getAttribute('href').split('?')[0];
                    }
                    return '';
                }"""
            )
            return value or ""
        except Exception:
            return ""

    @staticmethod
    def _is_already_following(aria_label: str) -> bool:
        """Return True if a follow button is in the already-following state.

        EN: 'Following' as a substring (won't match 'Follow X' because
        'follow x' doesn't contain 'following'). RU: 'отслеживаете'.
        """
        a = (aria_label or "").lower()
        return any(m in a for m in ALREADY_FOLLOWING_MARKERS)

    def _first_fresh_button(self, buttons, key_attr: str, already: set, processed: set):
        """Return the first button whose key attribute isn't yet acted on.

        Used by the action loops so they can re-query the live DOM each
        iteration and pick a single fresh handle, rather than iterating a
        stale list of handles captured before the previous click + scroll.
        """
        for btn in buttons:
            key = btn.get_attribute(key_attr) or ""
            if not key or key in already or key in processed:
                continue
            return btn, key
        return None, None

    def _first_fresh_like_button(self, buttons, already: set, processed: set):
        """Like-button variant of _first_fresh_button using stable post URN keys.

        Selector already guarantees these are unreacted buttons, so this
        only needs to skip posts already processed in the current session
        or in liked_posts.json.
        """
        for btn in buttons:
            key = self._post_key(btn)
            if not key or key in already or key in processed:
                continue
            return btn, key
        return None, None

    def _escalate_stuck(self, stage: int) -> bool:
        """Run progressively stronger recovery when the action loop is stuck.

        Returns True if recovery was applied and the caller should keep trying.
        Returns False to signal that the caller should bail this query.

        Stage 1: aggressive scroll (Home, several PageDown, End).
        Stage 2: page.reload() — drops the current DOM tree.
        Stage 3: recycle the Page — drops SPA state and JS heap.
        Stage 4: recycle the BrowserContext — drops ServiceWorker, HTTP cache,
                 and LinkedIn's client-side rate-limiter state.
        Stage 5+: bail.
        """
        print(f"  [STUCK] Escalating to stage {stage}")
        if stage == 1:
            self.page.keyboard.press("Home")
            time.sleep(1)
            for _ in range(4):
                self.page.keyboard.press("PageDown")
                time.sleep(0.3)
            self.page.keyboard.press("End")
            time.sleep(random.uniform(2, 3))
            return True
        if stage == 2:
            try:
                self.page.reload(wait_until="domcontentloaded", timeout=20000)
            except PlaywrightTimeout:
                print("  [STUCK] reload timed out")
            time.sleep(random.uniform(3, 5))
            return True
        if stage == 3:
            prev_url = self.page.url
            self._recycle_page()
            return self.navigator.goto_url(prev_url)
        if stage == 4:
            prev_url = self.page.url
            self._recycle_context()
            return self.navigator.goto_url(prev_url)
        print("  [STUCK] bailing — escalations exhausted")
        return False

    def _check_budget_recycle(self, variant: dict) -> bool:
        """Recycle the BrowserContext when the action budget is exhausted.

        Called from harvest success paths. Returns True if the caller may keep
        going (either no recycle needed, or recycle + re-navigation to the
        current variant succeeded). Returns False if recycling happened but
        re-navigation failed and the caller should bail the variant.
        """
        if self._action_count < RECYCLE_EVERY_N_ACTIONS:
            return True
        print(
            f"  [BUDGET] {RECYCLE_EVERY_N_ACTIONS} actions reached — "
            f"recycling context to drop accumulated state..."
        )
        self._action_count = 0
        self._recycle_context()
        if not self.navigator.restore_after_recycle(variant=variant):
            return False
        # The freshly navigated page opens at the TOP of the feed, which
        # contains the posts we just liked.  Scroll past them now so
        # LinkedIn's infinite-scroll loader surfaces new unreacted content
        # before the harvest loop runs its first query.
        print("  [BUDGET] Scrolling past already-seen content...")
        for _ in range(3):
            self.navigator.scroll_feed()
        return True
