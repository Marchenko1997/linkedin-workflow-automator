import random
import time

from config import LIKES_MAX_EMPTY_SCROLLS
from config import LIKES_PER_QUERY
from config import LIKES_QUERIES
from config import PAUSE_BETWEEN_QUERIES
from config import PAUSE_BETWEEN_VARIANTS
from locators.linkedin_locators import LIKE_BUTTON_SELECTOR


class LikeActionSpec:
    name = "like"
    max_scrolls = 40
    max_empty_scrolls = LIKES_MAX_EMPTY_SCROLLS

    def __init__(self, storage, behavior):
        self._storage = storage
        self._behavior = behavior

    def candidate_buttons(self, page):
        return page.query_selector_all(LIKE_BUTTON_SELECTOR)

    def first_fresh_button(self, buttons, processed):
        return self._behavior._first_fresh_like_button(
            buttons, self._storage.liked, processed
        )

    def pre_click(self, page, button):
        page.keyboard.press("Escape")
        time.sleep(0.3)
        button.scroll_into_view_if_needed()
        time.sleep(random.uniform(0.5, 1.5))

    def click(self, page, button):
        return self._behavior._safe_click(button)

    def verify_success(self, page, button):
        return self._behavior._verify_like_click(button)

    def on_success(self, key):
        self._storage.save_liked(key)


class LikeAction:
    def __init__(self, session, navigator, storage, runner, behavior):
        self.session = session
        self.navigator = navigator
        self.storage = storage
        self.runner = runner
        self._behavior = behavior

    def like(self, queries: list = None, per_query: int = LIKES_PER_QUERY):
        queries = queries or LIKES_QUERIES
        if not queries:
            print("[LIKE] No queries configured — skipping.")
            return 0
        total = 0
        start_time = time.time()

        print("\n" + "=" * 50)
        print(f"[LIKE] Already liked: {len(self.storage.liked)}")
        print("=" * 50)

        for i, query in enumerate(queries):
            if i > 0:
                pause = random.uniform(*PAUSE_BETWEEN_QUERIES)
                print(f"\n[PAUSE] {pause:.1f}s")
                time.sleep(pause)

            total += self._like_query(query, per_query)

        elapsed = time.time() - start_time
        print(
            f"\n[LIKE DONE] Session: {total} | All time: {len(self.storage.liked)} | {elapsed:.1f}s"
        )
        return total

    def _like_query(self, query: str, max_likes: int) -> int:
        print(f"\n[LIKE] '{query}'")
        likes_count = 0
        processed_keys = set()

        variants = self.navigator.likes_variant(query)
        for i, variant in enumerate(variants):
            if likes_count >= max_likes:
                break
            print(f"  [VARIANT {i + 1}/{len(variants)}] {variant['label']}")
            if not self.navigator.goto_variant(variant):
                continue
            got = self._harvest_content_likes(
                variant, max_likes - likes_count, processed_keys
            )
            likes_count += got
            if likes_count >= max_likes:
                break
            pause = random.uniform(*PAUSE_BETWEEN_VARIANTS)
            print(f"  [VARIANT PAUSE] {pause:.1f}s")
            time.sleep(pause)

        print(f"  [DONE] Liked {likes_count} for '{query}'")
        return likes_count

    def _harvest_content_likes(
        self, variant: dict, target: int, processed_keys: set
    ) -> int:
        return self.runner.run(
            LikeActionSpec(self.storage, self._behavior), variant, target, processed_keys
        )
