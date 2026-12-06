"""Opt-in private Telegram commands handled by a single local receiver."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from tradingagents.atomic_io import interprocess_file_lock

from .telegram import AtomicNotificationLedger
from .telegram_cursor import TelegramUpdateCursor, validated_updates
from .telegram_transport import (
    TRADINGAGENTS_TELEGRAM_BOT_ID, NotificationError, TelegramBotClient, private_chat_id,
)


_HELP = "TradingAgents 알림 봇\n/help 명령 목록\n/status 알림 수신기 상태"
_STATUS = "TradingAgents 알림 수신기가 응답했습니다.\n봇 ID 8432004971"


def receive_private_commands_once(
    state_root: Path, *, environ: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    env = os.environ if environ is None else environ
    if env.get("TRADINGAGENTS_TELEGRAM_RECEIVER_ENABLED", "").strip() != "1":
        return {"status": "DISABLED"}
    allowed_user = private_chat_id(env.get("TRADINGAGENTS_TELEGRAM_RECEIVER_USER_ID", ""))
    client = TelegramBotClient.from_env(source="private_commands", environ=env)
    if client.chat_id != allowed_user:
        raise NotificationError("Telegram receiver user does not own the configured private chat.",
                                code="TELEGRAM_RECEIVER_ALLOWLIST")
    now = datetime.now(timezone.utc)
    cursor = TelegramUpdateCursor(state_root, owner="private_commands", bot_id=TRADINGAGENTS_TELEGRAM_BOT_ID)
    responded = 0
    unknown = 0
    ledger = AtomicNotificationLedger(cursor.path.with_suffix(".replies.json"))
    try:
        with interprocess_file_lock(cursor.lock_path, timeout=0):
            offset = cursor.offset(cursor.read(), now=now)
            updates = validated_updates(client.read_updates(offset=offset), offset=offset)
            for update in updates:
                update_id = update["update_id"]
                reply = _reply(update, allowed_user=int(allowed_user))
                if reply:
                    delivery_id = f"telegram-command:{TRADINGAGENTS_TELEGRAM_BOT_ID}:{update_id}"
                    result = ledger.deliver(
                        event_key=delivery_id, chunks=[reply], buttons=None, receipt_metadata=client.receipt_metadata,
                        sender=lambda text, _: client.send_message(text, delivery_id=delivery_id),
                        prevent_ambiguous_retries=True,
                    )
                    responded += result["status"] == "SENT"
                    unknown += result["status"] == "DELIVERY_UNKNOWN"
                cursor.advance(update_id, now=now)
    except TimeoutError:
        raise NotificationError("Telegram private receiver already has an active owner.",
                                code="TELEGRAM_RECEIVER_BUSY") from None
    return {"status": "OK", "updates": len(updates), "replies": responded, "delivery_unknown": unknown,
            **client.receipt_metadata}


def _reply(update: dict[str, Any], *, allowed_user: int) -> str | None:
    message = update.get("message")
    if not isinstance(message, dict):
        return None
    chat, sender = message.get("chat"), message.get("from")
    if (not isinstance(chat, dict) or chat.get("type") != "private"
            or type(chat.get("id")) is not int or chat["id"] != allowed_user
            or not isinstance(sender, dict) or sender.get("is_bot") is not False
            or type(sender.get("id")) is not int or sender["id"] != allowed_user):
        return None
    content = message.get("text")
    if content == "/help":
        return _HELP
    if content == "/status":
        return _STATUS
    return None
