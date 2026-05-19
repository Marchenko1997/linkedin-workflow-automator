import time
from dataclasses import dataclass
from typing import Optional

from config import PROFILE_DIR
from locators.linkedin_locators import LIKE_BUTTON_IN_MAIN
from playwright.sync_api import TimeoutError as PlaywrightTimeout


@dataclass
class RestoreState:
    url: Optional[str]
    action_name: str
    variant: Optional[str]
    scroll_y: Optional[int]
    budget_generation: int


class Session:
    """Single owner of BrowserContext, Page, and lifecycle generation.

    All create/close/recycle operations go through this class. No action or
    mixin should call launch_persistent_context or context.close directly.
    """

    def __init__(self):
        self.context = None
        self.page = None
        self.generation = 0
        self._playwright = None

    def start(self, playwright) -> None:
        """Bind playwright and launch initial context + page."""
        self._playwright = playwright
        self._open_context()

    def close(self) -> None:
        """Close context cleanly and null out references. Idempotent."""
        try:
            if self.context is None:
                return
            try:
                self.context.close()
            except Exception as e:
                msg = str(e)
                if any(
                    token in msg
                    for token in ("Connection closed", "Target closed", "Browser has been closed",
                                  "connection", "driver")
                ):
                    print(f"[LIFECYCLE] event=context_close_shutdown msg={msg}")
                else:
                    print(f"[LIFECYCLE] event=context_close_error error={e}")
                    raise
        finally:
            self.context = None
            self.page = None

    def recycle(self, restore_state: RestoreState) -> None:
        """Full lifecycle handoff: null refs → close old → create new → restore → verify."""
        old_page_id = id(self.page) if self.page else None

        self.generation += 1
        gen = self.generation
        print(
            f"[LIFECYCLE] event=context_recycle_begin generation={gen}"
            f" old_url={restore_state.url} old_page_id={old_page_id}"
        )

        old_context = self.context
        self.page = None
        self.context = None

        if old_context:
            try:
                old_context.close()
                print(f"[LIFECYCLE] event=context_closed generation={gen}")
            except Exception as e:
                print(f"[LIFECYCLE] event=context_close_error generation={gen} error={e}")

        # Give Chromium time to release the persistent-profile lock.
        time.sleep(2)
        self._open_context()

        new_page_id = id(self.page) if self.page else None
        pages_count = len(self.context.pages) if self.context else 0
        print(
            f"[LIFECYCLE] event=page_acquired generation={gen}"
            f" new_page_id={new_page_id} url={self._safe_url()} pages_count={pages_count}"
        )

        if restore_state.url:
            print(f"[NAV] event=restore_begin generation={gen} target_url={restore_state.url}")
            try:
                self.page.goto(restore_state.url, wait_until="domcontentloaded", timeout=30000)
                print(f"[NAV] event=restore_done generation={gen} actual_url={self._safe_url()}")
            except PlaywrightTimeout:
                print(f"[NAV] event=restore_timeout generation={gen} target_url={restore_state.url}")
            except Exception as e:
                print(f"[NAV] event=restore_error generation={gen} error={e}")

        self._probe_health(gen)
        print(f"[LIFECYCLE] event=context_recycle_done generation={gen} url={self._safe_url()}")

    def recycle_page(self) -> None:
        """Drop current page and open a fresh one in the same context.

        Raises RuntimeError if context is None or already closed, so the
        caller can fall back to a full recycle instead of crashing.
        """
        if self.context is None:
            raise RuntimeError("recycle_page called but context is None")
        try:
            _ = self.context.pages  # raises if context is closed
        except Exception as e:
            raise RuntimeError(
                f"recycle_page: context is dead, cannot open new page: {e}"
            ) from e

        if self.page is not None:
            try:
                self.page.close()
            except Exception:
                pass
            self.page = None

        self.page = self.context.new_page()

    def assert_page_usable(self) -> None:
        """Raise RuntimeError if context or page is not alive."""
        if self.context is None:
            raise RuntimeError("Session context is None")
        if self.page is None:
            raise RuntimeError("Session page is None")
        try:
            self.page.evaluate("() => document.readyState")
        except Exception as e:
            raise RuntimeError(f"Page unusable: {e}") from e

    def snapshot_restore_state(
        self, action_name: str, variant: Optional[str] = None
    ) -> RestoreState:
        """Capture serialisable state needed to resume after recycle."""
        return RestoreState(
            url=self._safe_url(),
            action_name=action_name,
            variant=variant,
            scroll_y=None,
            budget_generation=self.generation,
        )

    def _open_context(self) -> None:
        self.context = self._playwright.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
            no_viewport=True,
            locale="en-US",
            args=["--start-maximized"],
        )
        pages = self.context.pages
        keep = next(
            (p for p in pages if p.url not in ("about:blank", "chrome://newtab/")),
            pages[0] if pages else None,
        )
        for p in pages:
            if p is not keep:
                try:
                    p.close()
                except Exception:
                    pass
        self.page = keep if keep is not None else self.context.new_page()

    def _safe_url(self) -> Optional[str]:
        if self.page is None:
            return None
        try:
            return self.page.url
        except Exception:
            return None

    def _probe_health(self, gen: int) -> None:
        """DOM readiness, candidate button count, and scroll probe — all logged."""
        ready_state = None
        dom_ok = False
        buttons_count = 0
        try:
            ready_state = self.page.evaluate("() => document.readyState")
            dom_ok = True
        except Exception as e:
            print(f"[HYDRATION] event=dom_probe_failed generation={gen} error={e}")
        try:
            btns = self.page.query_selector_all(LIKE_BUTTON_IN_MAIN)
            buttons_count = len(btns)
        except Exception:
            pass
        print(
            f"[HYDRATION] event=probe generation={gen}"
            f" ready_state={ready_state} buttons={buttons_count} dom_ok={dom_ok}"
        )

        scroll_ok = False
        try:
            self.page.keyboard.press("End")
            scroll_ok = True
            time.sleep(0.5)
        except Exception as e:
            print(f"[SCROLL] event=probe_failed generation={gen} error={e}")
        print(f"[SCROLL] event=probe generation={gen} method=keyboard.end ok={scroll_ok}")
