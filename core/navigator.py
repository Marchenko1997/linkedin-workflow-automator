from config import PEOPLE_SEARCH_MAX_PAGES


class NavigatorMixin:
    def _likes_variant(self, query: str) -> list[dict]:
        return self.navigator.likes_variant(query)

    def _content_variants(self, query: str) -> list[dict]:
        return self.navigator.content_variants(query)

    def _people_variants(
        self, query: str, max_pages: int = PEOPLE_SEARCH_MAX_PAGES
    ) -> list[dict]:
        return self.navigator.people_variants(query, max_pages)

    def _goto_search(self, variant: dict) -> bool:
        return self._goto_variant(variant)

    def _goto_variant(self, variant: dict) -> bool:
        return self.navigator.goto_variant(variant)

    def _recycle_context(self):
        """Delegate full context lifecycle handoff to Session."""
        restore_state = self.session.snapshot_restore_state("recycle")
        self.session.recycle(restore_state)

    def _goto_url(self, url: str) -> bool:
        return self.navigator.goto_url(url)
