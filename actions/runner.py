import random
import time
from typing import Protocol

from config import PAUSE_BETWEEN_ACTIONS


class ActionSpec(Protocol):
    """Interface each action must implement for the shared harvest loop."""

    name: str
    max_scrolls: int

    def candidate_buttons(self, page) -> list: ...
    def first_fresh_button(self, buttons: list, processed: set): ...
    def pre_click(self, page, button) -> None: ...
    def click(self, page, button) -> bool: ...
    def verify_success(self, page, button) -> bool: ...
    def on_success(self, key: str) -> None: ...


class ActionRunner:
    """Shared harvest loop for like and follow actions.

    Owns: stuck detection, scroll, recycle-budget check, dismiss overlays,
    and the main while-loop. Action-specific logic lives in ActionSpec.
    """

    def __init__(self, session, navigator, behavior):
        self.session = session
        self.navigator = navigator
        self._behavior = behavior

    def run(
        self,
        spec,
        variant: dict,
        target: int,
        processed_keys: set,
    ) -> int:
        """Run the harvest loop; return count of successful actions."""
        count = 0
        scroll_attempts = 0
        last_buttons_count = 0
        same_buttons_counter = 0
        stuck_stage = 0
        first_pass = True
        max_scrolls = getattr(spec, "max_scrolls", 40)

        while count < target and scroll_attempts < max_scrolls:
            page = self.session.page
            buttons = spec.candidate_buttons(page)

            if first_pass:
                print(f"  [DEBUG] Found {len(buttons)} {spec.name} buttons")
                first_pass = False

            if len(buttons) == last_buttons_count:
                same_buttons_counter += 1
            else:
                same_buttons_counter = 0
            last_buttons_count = len(buttons)

            if same_buttons_counter >= 5:
                stuck_stage += 1
                if not self._behavior._escalate_stuck(stuck_stage):
                    break
                same_buttons_counter = 0
                last_buttons_count = -1
                continue

            btn, key = spec.first_fresh_button(buttons, processed_keys)

            if btn is None:
                print(
                    f"  [SCROLL {scroll_attempts + 1}] no fresh {spec.name}"
                    f" among {len(buttons)} buttons"
                )
                self.navigator.scroll_feed()
                scroll_attempts += 1
                continue

            try:
                spec.pre_click(page, btn)
            except Exception as e:
                print(f"    [WARN] pre_click error: {e}")
                processed_keys.add(key)
                continue

            if not spec.click(page, btn):
                processed_keys.add(key)
                continue

            if not spec.verify_success(page, btn):
                print(f"    [WARN] {spec.name} verify failed: {key[:40]}")
                processed_keys.add(key)
                self._behavior._dismiss_overlays()
                continue

            print(f"    OK {spec.name}: {key[:40]}...")
            spec.on_success(key)
            processed_keys.add(key)
            count += 1
            self._behavior._action_count += 1

            stuck_stage = 0
            same_buttons_counter = 0
            last_buttons_count = -1

            time.sleep(0.5)
            self._behavior._dismiss_overlays()

            if not self._behavior._check_budget_recycle(variant):
                break

            pause = random.uniform(*PAUSE_BETWEEN_ACTIONS)
            print(f"    [PAUSE] {pause:.1f}s...")
            time.sleep(pause)

        return count
