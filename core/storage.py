import json
from pathlib import Path

from config import CONNECTED_FILE
from config import FOLLOWED_FILE
from config import LIKED_FILE


def _load_json_set(path: Path) -> set:
    if path.exists():
        return set(json.loads(path.read_text(encoding="utf-8")))
    return set()


def _save_json_set(data: set, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(list(data), ensure_ascii=False, indent=2), encoding="utf-8"
    )


class Storage:
    """Owns all persistent action sets and their save callbacks."""

    def __init__(self):
        # TODO: storage is not isolated per account — all profiles share the
        # same data files. Add a profile-specific namespace if running multiple
        # accounts simultaneously.
        print(
            f"[STORAGE] liked={LIKED_FILE} followed={FOLLOWED_FILE}"
            f" connected={CONNECTED_FILE} (shared across all profiles)"
        )
        self.liked = _load_json_set(LIKED_FILE)
        self.followed = _load_json_set(FOLLOWED_FILE)
        self.connected = _load_json_set(CONNECTED_FILE)

    def save_liked(self, key: str) -> None:
        self.liked.add(key)
        _save_json_set(self.liked, LIKED_FILE)

    def save_followed(self, key: str) -> None:
        self.followed.add(key)
        _save_json_set(self.followed, FOLLOWED_FILE)

    def save_connected(self, key: str) -> None:
        self.connected.add(key)
        _save_json_set(self.connected, CONNECTED_FILE)


class StorageMixin:
    def _load_storage(self, path: Path) -> set:
        return _load_json_set(path)

    def _save_storage(self, data: set, path: Path) -> None:
        _save_json_set(data, path)
