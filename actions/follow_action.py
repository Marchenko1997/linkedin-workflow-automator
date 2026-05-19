import random
import time

from config import ENABLE_PEOPLE_SEARCH_FOLLOW_FALLBACK
from config import FOLLOWS_PER_QUERY
from config import FOLLOWS_QUERIES
from config import PAUSE_BETWEEN_QUERIES
from config import PAUSE_BETWEEN_VARIANTS
from locators.linkedin_locators import FOLLOW_BUTTON_SELECTOR


class FollowActionSpec:
    name = "follow"
    max_scrolls = 20

    def __init__(self, storage, behavior):
        self._storage = storage
        self._behavior = behavior

    def candidate_buttons(self, page):
        raw = page.query_selector_all(FOLLOW_BUTTON_SELECTOR)
        return [
            b
            for b in raw
            if not self._behavior._is_already_following(b.get_attribute("aria-label") or "")
        ]

    def first_fresh_button(self, buttons, processed):
        return self._behavior._first_fresh_button(
            buttons, "aria-label", self._storage.followed, processed
        )

    def pre_click(self, page, button):
        button.scroll_into_view_if_needed()
        time.sleep(random.uniform(0.5, 1.5))

    def click(self, page, button):
        return self._behavior._safe_click(button)

    def verify_success(self, page, button):
        return True

    def on_success(self, key):
        self._storage.save_followed(key)


class FollowAction:
    def __init__(self, session, navigator, storage, runner, behavior):
        self.session = session
        self.navigator = navigator
        self.storage = storage
        self.runner = runner
        self._behavior = behavior

    def follow(self, queries: list = None, per_query: int = FOLLOWS_PER_QUERY):
        queries = queries or FOLLOWS_QUERIES
        if not queries:
            print("[FOLLOW] No queries configured — skipping.")
            return 0
        total = 0
        start_time = time.time()

        print("\n" + "=" * 50)
        print(f"[FOLLOW] Already followed: {len(self.storage.followed)}")
        print("=" * 50)

        for i, query in enumerate(queries):
            if i > 0:
                pause = random.uniform(*PAUSE_BETWEEN_QUERIES)
                print(f"\n[PAUSE] {pause:.1f}s")
                time.sleep(pause)

            total += self._follow_query(query, per_query)

        elapsed = time.time() - start_time
        print(
            f"\n[FOLLOW DONE] Session: {total} | All time: {len(self.storage.followed)} | {elapsed:.1f}s"
        )
        return total

    def _follow_query(self, query: str, max_follows: int) -> int:
        print(f"\n[FOLLOW] '{query}'")
        follows_count = 0
        processed_keys = set()

        variants = self.navigator.content_variants(query)
        if ENABLE_PEOPLE_SEARCH_FOLLOW_FALLBACK:
            variants = variants + self.navigator.people_variants(query, max_pages=5)

        for i, variant in enumerate(variants):
            if follows_count >= max_follows:
                break
            print(f"  [VARIANT {i + 1}/{len(variants)}] {variant['label']}")
            if not self.navigator.goto_variant(variant):
                continue
            got = self._harvest_follows(
                variant, max_follows - follows_count, processed_keys
            )
            follows_count += got
            if follows_count >= max_follows:
                break
            pause = random.uniform(*PAUSE_BETWEEN_VARIANTS)
            print(f"  [VARIANT PAUSE] {pause:.1f}s")
            time.sleep(pause)

        print(f"  [DONE] Followed {follows_count} for '{query}'")
        return follows_count

    def _harvest_follows(self, variant: dict, target: int, processed_keys: set) -> int:
        return self.runner.run(
            FollowActionSpec(self.storage, self._behavior), variant, target, processed_keys
        )
