import random
import time
from urllib.parse import urlparse

from config import CONNECT_QUERIES
from config import CONNECTS_PER_QUERY
from config import PAUSE_BETWEEN_ACTIONS
from config import PAUSE_BETWEEN_QUERIES
from config import PAUSE_BETWEEN_VARIANTS
from locators.linkedin_locators import CONNECT_INVITE_FOR_PROFILE_SELECTOR
from locators.linkedin_locators import CONNECT_INVITE_SELECTOR
from locators.linkedin_locators import DIALOG_SELECTOR
from locators.linkedin_locators import SEND_BUTTON_SELECTOR
from playwright.sync_api import TimeoutError as PlaywrightTimeout


def _is_still_on_people_search(url: str) -> bool:
    """Check page path only — ignores query params like skipRedirect=true."""
    return "search/results/people" in urlparse(url).path


class ConnectAction:
    def __init__(self, session, navigator, storage, behavior):
        self.session = session
        self.navigator = navigator
        self.storage = storage
        self._behavior = behavior

    def connect(self, queries: list = None, per_query: int = CONNECTS_PER_QUERY):
        queries = queries or CONNECT_QUERIES
        if not queries:
            print("[CONNECT] No queries configured — skipping.")
            return 0
        total = 0
        start_time = time.time()

        print("\n" + "=" * 50)
        print(f"[CONNECT] Already connected: {len(self.storage.connected)}")
        print("=" * 50)

        for i, query in enumerate(queries):
            if i > 0:
                pause = random.uniform(*PAUSE_BETWEEN_QUERIES)
                print(f"\n[PAUSE] {pause:.1f}s")
                time.sleep(pause)

            total += self._connect_query(query, per_query)

        elapsed = time.time() - start_time
        print(
            f"\n[CONNECT DONE] Session: {total} | All time: {len(self.storage.connected)} | {elapsed:.1f}s"
        )
        return total

    _TEXT_SELECTOR = (
        "xpath=//main//*[(self::button or self::a) and ("
        "normalize-space(.)='\u0423\u0441\u0442\u0430\u043d\u043e\u0432\u0438\u0442\u044c \u043a\u043e\u043d\u0442\u0430\u043a\u0442'"
        " or normalize-space(.)='Connect')]"
    )
    _KEY_JS = (
        "el => { const c = el.closest('li') || el.parentElement.parentElement;"
        " const a = c && c.querySelector('a[href*=\"/in/\"]');"
        " return a ? a.href.split('?')[0] : (el.getAttribute('aria-label') || ''); }"
    )

    def _find_connect_candidates(self) -> list:
        """Return [(key, element)] for connect buttons: by aria-label OR by text."""
        page = self.session.page
        found, seen = [], set()
        for sel in (CONNECT_INVITE_SELECTOR, self._TEXT_SELECTOR):
            for el in page.query_selector_all(sel):
                try:
                    key = el.evaluate(self._KEY_JS)
                except Exception:
                    continue
                if key and key not in seen:
                    seen.add(key)
                    found.append((key, el))
        return found

    def _collect_connect_buttons(self) -> list:
        """Snapshot connect-invite buttons from the current people-search page."""
        return [{"label": key} for key, _ in self._find_connect_candidates()]

    def _connect_query(self, query: str, max_connects: int) -> int:
        """Outer loop: walk people-search pagination variants until target hit."""
        print(f"\n[CONNECT] '{query}'")
        connects_count = 0
        visited_profiles = set()

        variants = self.navigator.people_variants(query)
        for i, variant in enumerate(variants):
            if connects_count >= max_connects:
                break
            print(f"  [VARIANT {i + 1}/{len(variants)}] {variant['label']}")
            if not self.navigator.goto_variant(variant):
                continue
            actual_url = self.session.page.url
            if not _is_still_on_people_search(actual_url):
                print(f"  [ERROR] Redirect away from people-search: {actual_url}")
                break
            print(f"  [NAV] people-search confirmed url={actual_url}")
            got = self._harvest_connects(
                variant, max_connects - connects_count, visited_profiles
            )
            connects_count += got
            if connects_count >= max_connects:
                break
            pause = random.uniform(*PAUSE_BETWEEN_VARIANTS)
            print(f"  [VARIANT PAUSE] {pause:.1f}s")
            time.sleep(pause)

        print(f"  [DONE] Connected {connects_count} for '{query}'")
        return connects_count

    def _harvest_connects(
        self, variant: dict, target: int, visited_profiles: set
    ) -> int:
        """Inner harvest: send connect invites for the current people-search page."""
        self.navigator.scroll_feed()

        try:
            print(f"[CONNECT DEBUG] url={self.session.page.url}")
        except Exception:
            print("[CONNECT DEBUG] url=unavailable")
        try:
            all_btns = self.session.page.query_selector_all("xpath=//main//button")
            print(f"[CONNECT DEBUG] main total buttons={len(all_btns)}")
            labeled = self.session.page.query_selector_all("xpath=//main//button[@aria-label]")
            print(f"[CONNECT DEBUG] labeled buttons count={len(labeled)}")
            samples = []
            for btn in labeled[:10]:
                try:
                    lbl = btn.get_attribute("aria-label")
                    if lbl:
                        samples.append(lbl)
                except Exception:
                    pass
            print(f"[CONNECT DEBUG] aria-label samples={samples}")
        except Exception as e:
            print(f"[CONNECT DEBUG] probe error: {e}")

        buttons_data = self._collect_connect_buttons()
        print(f"  Found {len(buttons_data)} connect buttons on this variant")
        if not buttons_data:
            return 0

        connects_count = 0
        for btn_data in buttons_data:
            if connects_count >= target:
                break

            profile_key = btn_data["label"]

            if profile_key in self.storage.connected or profile_key in visited_profiles:
                continue
            visited_profiles.add(profile_key)

            try:
                btn = next(
                    (el for k, el in self._find_connect_candidates() if k == profile_key),
                    None,
                )
                if not btn:
                    print(f"    - Button gone: {profile_key}")
                    continue

                time.sleep(0.5)
                btn.scroll_into_view_if_needed()
                time.sleep(random.uniform(0.5, 1.0))

                if not self._behavior._safe_click(btn):
                    continue
                time.sleep(2.5)

                dialog = self.session.page.query_selector(DIALOG_SELECTOR)
                if not dialog:
                    print(f"    [WARN] No dialog: {profile_key}")
                    self.session.page.keyboard.press("Escape")
                    time.sleep(1)
                    continue

                all_btns = dialog.query_selector_all("button")
                send_btn = dialog.query_selector(SEND_BUTTON_SELECTOR)
                if not send_btn:
                    for b in all_btns:
                        txt = b.inner_text().strip().lower()
                        if txt in (
                            "отправить",
                            "send",
                            "отправить без заметки",
                            "send without a note",
                        ):
                            send_btn = b
                            break

                if send_btn:
                    try:
                        send_btn.click(timeout=5000)
                    except PlaywrightTimeout:
                        try:
                            send_btn.evaluate("el => el.click()")
                        except Exception as e:
                            print(f"    [WARN] send_btn JS fallback failed: {e}")
                            self.session.page.keyboard.press("Escape")
                            time.sleep(1)
                            continue
                    print(f"    [OK] Connected: {profile_key}")
                    self.storage.save_connected(profile_key)
                    connects_count += 1
                    self._behavior._action_count += 1

                    if not self._behavior._check_budget_recycle(variant):
                        return connects_count

                    pause = random.uniform(*PAUSE_BETWEEN_ACTIONS)
                    print(f"    [PAUSE] {pause:.1f}s...")
                    time.sleep(pause)
                else:
                    print(f"    [WARN] No send button in dialog: {profile_key}")
                    self.session.page.keyboard.press("Escape")
                    time.sleep(1)

            except Exception as e:
                print(f"    [WARN] Error: {e}")
                self.session.page.keyboard.press("Escape")
                time.sleep(1)
                continue

        return connects_count
