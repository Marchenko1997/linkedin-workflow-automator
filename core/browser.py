from config import PROFILE_DIR
from playwright.sync_api import sync_playwright


class BrowserMixin:
    def start(self):
        PROFILE_DIR.mkdir(parents=True, exist_ok=True)
        self.playwright = sync_playwright().start()
        self.session.start(self.playwright)

    def stop(self):
        self.session.close()
        if self.playwright:
            self.playwright.stop()

    def _recycle_page(self):
        """Drop the current Page and open a fresh one in the same context."""
        self.session.recycle_page()
