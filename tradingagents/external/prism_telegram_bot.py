from __future__ import annotations

import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import requests

from tradingagents.atomic_io import interprocess_file_lock
from tradingagents.notifications.telegram_cursor import TelegramUpdateCursor, validated_updates
from tradingagents.notifications.telegram_transport import (
    TRADINGAGENTS_TELEGRAM_BOT_ID, NotificationError, TelegramBotApi, update_parameters,
)

from .prism_models import PrismIngestionResult, PrismSourceKind
from .prism_telegram_common import (
    PrismTelegramCollection,
    PrismTelegramDocument,
    PrismTelegramMessage,
    PrismTelegramRuntimeConfig,
    extract_pdf_text_summary,
    looks_like_pdf_document,
    messages_to_ingestion,
    normalize_channel,
)


def load_telegram_bot_api(
    config: PrismTelegramRuntimeConfig | Any,
    *,
    default_market: str | None = None,
) -> PrismIngestionResult:
    collection = collect_bot_api_messages(config)
    return messages_to_ingestion(collection, default_market=default_market)


def collect_bot_api_messages(config: PrismTelegramRuntimeConfig | Any) -> PrismTelegramCollection:
    cfg = config if isinstance(config, PrismTelegramRuntimeConfig) else PrismTelegramRuntimeConfig()
    ingested_at = datetime.now().astimezone()
    if not cfg.enabled:
        return PrismTelegramCollection(
            enabled=False,
            ok=True,
            source_kind=PrismSourceKind.TELEGRAM_BOT_API,
            source=_source(cfg),
            ingested_at=ingested_at,
        )
    token = _first_text(os.getenv("PRISM_TELEGRAM_BOT_TOKEN"), cfg.bot_token)
    if not token:
        return _failed_collection(cfg, ingested_at, "telegram_bot_token_missing")
    if cfg.mode not in {"bot_api", "bot"} or os.getenv("PRISM_TELEGRAM_BOT_POLLER_ENABLED") != "1":
        return _failed_collection(cfg, ingested_at, "telegram_prism_bot_poller_disabled")
    raw_bot_id = os.getenv("PRISM_TELEGRAM_BOT_ID", "").strip()
    if not re.fullmatch(r"[1-9][0-9]{0,15}", raw_bot_id) or int(raw_bot_id) == TRADINGAGENTS_TELEGRAM_BOT_ID:
        return _failed_collection(cfg, ingested_at, "telegram_prism_bot_identity_invalid")
    state_dir = os.getenv("PRISM_TELEGRAM_BOT_STATE_DIR", "").strip()
    if not state_dir:
        return _failed_collection(cfg, ingested_at, "telegram_prism_bot_state_missing")
    try:
        bot_id = int(raw_bot_id)
        api = TelegramBotApi(bot_token=token, expected_bot_id=bot_id, timeout_seconds=cfg.timeout_seconds)
        cursor = TelegramUpdateCursor(Path(state_dir).expanduser(), owner="prism_channel", bot_id=bot_id)
        with interprocess_file_lock(cursor.lock_path, timeout=0):
            state = cursor.read()
            offset = cursor.offset(state, now=ingested_at)
            payload = update_parameters(offset, cfg.max_messages, ["channel_post"])
            updates = validated_updates(api.request("getUpdates", payload), offset=offset)
            retained = state.get("retained_updates", [])
            combined = validated_updates([*retained, *updates], offset=None)
            earliest = ingested_at - timedelta(minutes=cfg.lookback_minutes) if cfg.lookback_minutes > 0 else None
            # Keep eligible source posts in the same atomic write as the offset.
            # A later poll can recover them if a report process stops before archiving.
            eligible = _eligible_updates(combined, cfg, earliest=earliest, latest=ingested_at)
            if updates:
                cursor.advance(updates[-1]["update_id"], now=ingested_at, retained_updates=eligible)
            messages = _messages_from_updates(eligible, cfg, token=token)
    except TimeoutError:
        return _failed_collection(cfg, ingested_at, "telegram_prism_bot_poller_busy")
    except NotificationError as exc:
        return _failed_collection(cfg, ingested_at, f"telegram_bot_api_failed:{exc.code}")
    except (OSError, TypeError, ValueError):
        return _failed_collection(cfg, ingested_at, "telegram_prism_bot_state_failed")
    return PrismTelegramCollection(
        enabled=True,
        ok=True,
        source_kind=PrismSourceKind.TELEGRAM_BOT_API,
        source=_source(cfg),
        ingested_at=ingested_at,
        messages=tuple(messages[: cfg.max_messages]),
        warnings=tuple() if messages else ("telegram_bot_api_no_updates",),
    )


def _eligible_updates(
    updates: list[dict[str, Any]],
    cfg: PrismTelegramRuntimeConfig,
    *,
    earliest: datetime | None,
    latest: datetime,
) -> list[dict[str, Any]]:
    channel = normalize_channel(cfg.channel)
    eligible = []
    for update in updates:
        message = update.get("channel_post")
        if not isinstance(message, dict):
            continue
        chat = message.get("chat")
        if (not isinstance(chat, dict) or chat.get("type") != "channel"
                or normalize_channel(chat.get("username")) != channel or not channel):
            continue
        posted_at = _date_from_unix(message.get("date"))
        if posted_at is None or posted_at > latest or (earliest is not None and posted_at < earliest):
            continue
        # Preserve only the allowed channel fields used by the collector.
        material = {key: message[key] for key in ("message_id", "date", "text", "caption", "document")
                    if key in message}
        eligible.append({"update_id": update["update_id"], "channel_post": material | {"chat": chat}})
    return eligible[-cfg.max_messages:]


def _messages_from_updates(
    updates: list[dict[str, Any]],
    cfg: PrismTelegramRuntimeConfig,
    *,
    token: str,
) -> list[PrismTelegramMessage]:
    channel = normalize_channel(cfg.channel)
    messages: list[PrismTelegramMessage] = []
    for update in updates:
        raw_message = update["channel_post"]
        message_id = str(raw_message.get("message_id") or "")
        if not message_id:
            continue
        posted_at = _date_from_unix(raw_message.get("date"))
        text = str(raw_message.get("text") or raw_message.get("caption") or "")
        document = _document(raw_message, cfg, token=token, channel=channel)
        messages.append(
            PrismTelegramMessage(
                message_id=message_id,
                channel=channel,
                url=f"https://t.me/{channel}/{message_id}",
                posted_at=posted_at,
                text=text,
                documents=tuple([document] if document else []),
                raw={
                    "update_id": update.get("update_id"),
                    "message_id": raw_message.get("message_id"),
                    "chat_username": channel,
                },
            )
        )
    messages.sort(key=lambda item: int(item.message_id) if item.message_id.isdigit() else 0, reverse=True)
    return messages


def _document(
    raw_message: dict[str, Any],
    cfg: PrismTelegramRuntimeConfig,
    *,
    token: str,
    channel: str,
) -> PrismTelegramDocument | None:
    raw = raw_message.get("document")
    if not isinstance(raw, dict):
        return None
    filename = _first_text(raw.get("file_name"))
    size = raw.get("file_size")
    document = PrismTelegramDocument(
        filename=filename,
        url=f"https://t.me/{channel}/{raw_message.get('message_id')}",
        size_bytes=int(size) if isinstance(size, int) else None,
        mime_type=_first_text(raw.get("mime_type")),
    )
    if not cfg.download_pdfs:
        return document
    if not looks_like_pdf_document(filename, document.mime_type):
        return document
    if document.size_bytes is not None and document.size_bytes > cfg.max_pdf_bytes:
        return PrismTelegramDocument(**{**document.to_dict(), "text_summary": {"status": "skipped", "warning": "telegram_pdf_too_large"}})
    file_id = _first_text(raw.get("file_id"))
    if not file_id:
        return document
    try:
        local_path = _download_file(token, file_id, cfg, filename=filename or f"{raw_message.get('message_id')}.pdf")
        summary = extract_pdf_text_summary(local_path)
        return PrismTelegramDocument(**{**document.to_dict(), "local_path": str(local_path), "text_summary": summary})
    except (requests.RequestException, OSError, RuntimeError, ValueError):
        return PrismTelegramDocument(**{**document.to_dict(), "text_summary": {"status": "failed", "warning": "telegram_bot_pdf_download_failed"}})


def _download_file(token: str, file_id: str, cfg: PrismTelegramRuntimeConfig, *, filename: str) -> Path:
    file_response = requests.post(
        f"https://api.telegram.org/bot{token}/getFile",
        json={"file_id": file_id},
        timeout=cfg.timeout_seconds,
        allow_redirects=False,
    )
    file_response.raise_for_status()
    payload = file_response.json()
    if not payload.get("ok"):
        raise RuntimeError("Telegram getFile request failed.")
    file_path = ((payload.get("result") or {}).get("file_path") or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+", file_path):
        raise RuntimeError("Telegram getFile did not include a safe file path.")
    download_url = f"https://api.telegram.org/file/bot{token}/{file_path}"
    target_dir = _private_archive_dir(cfg)
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / _safe_filename(filename)
    total = 0
    with requests.get(download_url, timeout=cfg.timeout_seconds, stream=True, allow_redirects=False) as response:
        if response.status_code != 200:
            raise RuntimeError("Telegram file download failed.")
        with target.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=65536):
                total += len(chunk)
                if total > cfg.max_pdf_bytes:
                    raise RuntimeError("Telegram file download exceeded the configured size limit.")
                handle.write(chunk)
    return target


def _private_archive_dir(cfg: PrismTelegramRuntimeConfig) -> Path:
    raw = _first_text(cfg.private_archive_dir, os.getenv("PRISM_TELEGRAM_PRIVATE_ARCHIVE_DIR"))
    return Path(raw or ".runtime/prism-telegram-private").expanduser()


def _failed_collection(
    cfg: PrismTelegramRuntimeConfig,
    ingested_at: datetime,
    warning: str,
) -> PrismTelegramCollection:
    return PrismTelegramCollection(
        enabled=True,
        ok=False,
        source_kind=PrismSourceKind.TELEGRAM_BOT_API,
        source=_source(cfg),
        ingested_at=ingested_at,
        warnings=(warning,),
    )


def _source(cfg: PrismTelegramRuntimeConfig) -> str:
    return f"telegram:bot_api:@{normalize_channel(cfg.channel)}"


def _date_from_unix(value: Any) -> datetime | None:
    try:
        return datetime.fromtimestamp(value, tz=timezone.utc) if type(value) is int else None
    except (OverflowError, ValueError, OSError):
        return None


def _first_text(*values: Any) -> str | None:
    for value in values:
        text = str(value or "").strip()
        if text:
            return text
    return None


def _safe_filename(value: str) -> str:
    text = re.sub(r"[^A-Za-z0-9가-힣_. -]+", "_", str(value or "")).strip(" .")
    return text[:160] or "telegram.pdf"
