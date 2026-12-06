"""Local, bot-specific offset state for Telegram update owners."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal

from tradingagents.atomic_io import atomic_write_json

from .telegram_transport import NotificationError


class TelegramUpdateCursor:
    def __init__(self, root: Path, *, owner: Literal["private_commands", "prism_channel"], bot_id: int):
        self.path = root / owner / f"bot-{bot_id}.json"
        self.lock_path = self.path.with_suffix(".lock")
        self.binding = {"schema": "tradingagents.telegram-update-cursor/v1", "owner": owner, "bot_id": bot_id}

    def read(self) -> dict[str, Any]:
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        except (OSError, ValueError):
            raise NotificationError("Telegram update cursor is unreadable.", code="TELEGRAM_CURSOR_INVALID") from None
        if (not isinstance(payload, dict) or any(payload.get(key) != value for key, value in self.binding.items())
                or type(payload.get("last_update_id")) is not int or payload["last_update_id"] < 0):
            raise NotificationError("Telegram update cursor binding is invalid.", code="TELEGRAM_CURSOR_INVALID")
        return payload

    def offset(self, state: dict[str, Any], *, now: datetime) -> int | None:
        if not state:
            return None
        try:
            updated_at = datetime.fromisoformat(state["updated_at"])
            age = now - updated_at
        except (KeyError, TypeError, ValueError):
            raise NotificationError("Telegram update cursor has no valid timestamp.",
                                    code="TELEGRAM_CURSOR_INVALID") from None
        if age >= timedelta(days=7):
            # The next update ID can be assigned randomly after a week without updates.
            return None
        return state["last_update_id"] + 1

    def advance(self, update_id: int, *, now: datetime, retained_updates: list[dict[str, Any]] | None = None) -> None:
        state = {**self.binding, "last_update_id": update_id, "updated_at": now.astimezone(timezone.utc).isoformat()}
        if retained_updates is not None:
            state["retained_updates"] = retained_updates
        atomic_write_json(self.path, state)


def validated_updates(result: Any, *, offset: int | None) -> list[dict[str, Any]]:
    if not isinstance(result, list) or any(
        not isinstance(update, dict) or type(update.get("update_id")) is not int or update["update_id"] < 0
        for update in result
    ):
        raise NotificationError("Telegram update receipt is invalid.", code="TELEGRAM_UPDATES_INVALID")
    unique = {
        update["update_id"]: update
        for update in result if offset is None or update["update_id"] >= offset
    }
    return [unique[update_id] for update_id in sorted(unique)]
