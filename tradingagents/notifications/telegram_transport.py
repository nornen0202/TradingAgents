"""Telegram credentials, identity checks, and delivery acknowledgements."""

from __future__ import annotations

import errno
import hashlib
import http.client
import json
import logging
import math
import os
import re
import socket
import threading
import time
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Literal, Mapping, Sequence


TRADINGAGENTS_TELEGRAM_BOT_ID = 8432004971
TelegramScope = Literal["project", "deployment"]
_ENV_PREFIXES: dict[TelegramScope, str] = {
    "project": "TRADINGAGENTS_TELEGRAM",
    "deployment": "DEPLOYMENT_TELEGRAM",
}
_LOGGER = logging.getLogger(__name__)
_TOKEN = re.compile(r"([1-9][0-9]{0,15}):[A-Za-z0-9_-]{1,256}")
_ID = re.compile(r"[1-9][0-9]{0,15}")
_MAX_INLINE_RETRY_SECONDS = 60.0
_API_ERRORS = {
    400: "TELEGRAM_BAD_REQUEST",
    401: "TELEGRAM_UNAUTHORIZED",
    403: "TELEGRAM_FORBIDDEN",
    404: "TELEGRAM_NOT_FOUND",
    409: "TELEGRAM_CONFLICT",
    429: "TELEGRAM_RATE_LIMITED",
}


class NotificationError(RuntimeError):
    """A safe-to-display notification failure."""

    def __init__(self, message: str, *, code: str = "NOTIFICATION_ERROR", retry_after: float | None = None):
        super().__init__(message)
        self.code = code
        self.retry_after = retry_after


class TelegramNotSent(NotificationError):
    """The request failed before delivery or Telegram explicitly rejected it."""


class TelegramDeliveryUnknown(NotificationError):
    """Telegram may have accepted the request before its receipt was lost."""


@dataclass(frozen=True)
class TelegramCredentials:
    bot_token: str = field(repr=False)
    chat_id: str = field(repr=False)
    scope: str


def resolve_telegram_credentials(
    *,
    scope: TelegramScope = "project",
    environ: Mapping[str, str] | None = None,
) -> TelegramCredentials:
    env = os.environ if environ is None else environ
    prefix = _ENV_PREFIXES.get(scope)
    if prefix is None:
        raise TelegramNotSent("Telegram credential scope is invalid.", code="TELEGRAM_SCOPE_INVALID")
    token_key = f"{prefix}_BOT_TOKEN"
    chat_id_key = f"{prefix}_NOTIFICATION_CHAT_ID"
    token = env.get(token_key, "").strip()
    chat_id = env.get(chat_id_key, "").strip()
    if token_key in env or chat_id_key in env or scope == "deployment":
        if not token or not chat_id:
            raise TelegramNotSent(
                f"{prefix}_BOT_TOKEN and {prefix}_NOTIFICATION_CHAT_ID are required together.",
                code="TELEGRAM_CREDENTIALS_MISSING",
            )
        return TelegramCredentials(token, private_chat_id(chat_id), scope)

    if env.get("TRADINGAGENTS_TELEGRAM_ALLOW_LEGACY_ENV", "").strip() != "1":
        raise TelegramNotSent(
            f"{prefix}_BOT_TOKEN and {prefix}_NOTIFICATION_CHAT_ID are required.",
            code="TELEGRAM_CREDENTIALS_MISSING",
        )
    token = env.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = env.get("TELEGRAM_NOTIFICATION_CHAT_ID", "").strip()
    allowed_chat_id = env.get("TRADINGAGENTS_TELEGRAM_LEGACY_ALLOWED_CHAT_ID", "").strip()
    if not token or not chat_id or chat_id != allowed_chat_id:
        raise TelegramNotSent(
            "Telegram legacy credentials require the explicitly approved private recipient.",
            code="TELEGRAM_LEGACY_DESTINATION_MISMATCH",
        )
    return TelegramCredentials(token, private_chat_id(allowed_chat_id), "legacy")


def private_chat_id(value: str | int) -> str:
    normalized = str(value).strip()
    if not _ID.fullmatch(normalized):
        raise TelegramNotSent(
            "Telegram destination must identify a private user chat.",
            code="TELEGRAM_DESTINATION_INVALID",
        )
    return normalized


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class TelegramBotApi:
    """Authenticated Bot API transport with no secret-bearing error details."""

    def __init__(
        self,
        *,
        bot_token: str,
        expected_bot_id: int,
        timeout_seconds: float = 20.0,
        max_attempts: int = 4,
        sleep: Callable[[float], None] = time.sleep,
        opener: Callable[..., Any] | None = None,
    ) -> None:
        token_match = _TOKEN.fullmatch(bot_token)
        if token_match is None:
            raise TelegramNotSent("Telegram bot token has an invalid format.", code="TELEGRAM_TOKEN_INVALID")
        if int(token_match[1]) != expected_bot_id:
            raise TelegramNotSent("Telegram bot ID does not match its assigned scope.", code="TELEGRAM_BOT_MISMATCH")
        self._api_base = f"https://api.telegram.org/bot{bot_token}"
        self._expected_bot_id = expected_bot_id
        self._timeout_seconds = max(1.0, float(timeout_seconds))
        self._max_attempts = max(1, int(max_attempts))
        self._sleep = sleep
        self._opener = urllib.request.build_opener(_NoRedirect()).open if opener is None else opener
        self._identity_lock = threading.Lock()
        self.bot_id: int | None = None

    def verify_identity(self) -> int:
        with self._identity_lock:
            if self.bot_id is None:
                identity = self._request("getMe", {})
                if (not isinstance(identity, dict) or identity.get("is_bot") is not True
                        or type(identity.get("id")) is not int
                        or identity["id"] != self._expected_bot_id):
                    raise TelegramNotSent(
                        "Telegram getMe did not verify the assigned bot.", code="TELEGRAM_BOT_MISMATCH",
                    )
                self.bot_id = identity["id"]
            return self.bot_id

    def request(self, method: Literal["getChat", "getUpdates", "sendMessage"], payload: dict[str, Any]) -> Any:
        self.verify_identity()
        return self._request(method, payload)

    def _request(self, method: str, payload: dict[str, Any]) -> Any:
        sending = method == "sendMessage"
        try:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        except (TypeError, ValueError):
            raise TelegramNotSent("Telegram request is invalid.", code="TELEGRAM_REQUEST_INVALID") from None
        request = urllib.request.Request(
            f"{self._api_base}/{method}",
            data=data,
            method="POST",
            headers={"Content-Type": "application/json", "User-Agent": "TradingAgents-notifier"},
        )
        for attempt in range(1, self._max_attempts + 1):
            backoff = min(2 ** (attempt - 1), 8)
            try:
                status, body = self._response(request)
            except ValueError:
                if sending:
                    raise TelegramDeliveryUnknown(
                        "Telegram response was invalid.", code="TELEGRAM_RECEIPT_UNVERIFIED",
                    ) from None
                raise TelegramNotSent("Telegram response was invalid.", code="TELEGRAM_RECEIPT_UNVERIFIED") from None
            except (OSError, http.client.HTTPException) as exc:
                reason = exc.reason if isinstance(exc, urllib.error.URLError) else exc
                if isinstance(reason, TimeoutError):
                    code = "TELEGRAM_TIMEOUT"
                else:
                    code = "TELEGRAM_NETWORK_ERROR"
                if sending and not _definite_connection_failure(reason):
                    raise TelegramDeliveryUnknown("Telegram delivery receipt was lost.", code=code) from None
                if attempt == self._max_attempts:
                    raise TelegramNotSent("Telegram connection failed.", code=code) from None
                self._sleep(backoff)
                continue

            if status == 200 and body.get("ok") is True:
                return body.get("result")
            # Telegram can report its method error inside an otherwise valid HTTP response.
            error_code = body.get("error_code")
            if status == 200 and body.get("ok") is False and type(error_code) is int and 400 <= error_code <= 599:
                status = error_code
            rate_limited = status == 429 and body.get("ok") is False
            if rate_limited:
                retry_after = _retry_after(body)
                delay = backoff if retry_after is None else retry_after
                if attempt < self._max_attempts and delay <= _MAX_INLINE_RETRY_SECONDS:
                    self._sleep(delay)
                    continue
                raise TelegramNotSent(
                    "Telegram rate limit rejected the request (HTTP 429).",
                    code=_API_ERRORS[429], retry_after=delay,
                )
            if sending and not (400 <= status < 500 and body.get("ok") is False):
                raise TelegramDeliveryUnknown(
                    "Telegram response could not prove delivery or rejection.",
                    code=_API_ERRORS.get(status, "TELEGRAM_RECEIPT_UNVERIFIED"),
                )
            if not sending and 500 <= status <= 599 and attempt < self._max_attempts:
                self._sleep(backoff)
                continue
            code = _API_ERRORS.get(status, "TELEGRAM_REQUEST_REJECTED")
            raise TelegramNotSent(f"Telegram request failed (HTTP {status}).", code=code)
        raise TelegramNotSent("Telegram request exhausted all attempts.", code="TELEGRAM_NETWORK_ERROR")

    def _response(self, request: urllib.request.Request) -> tuple[int, dict[str, Any]]:
        try:
            with self._opener(request, timeout=self._timeout_seconds) as response:
                status = int(getattr(response, "status", 200))
                raw = response.read()
        except urllib.error.HTTPError as exc:
            status = int(exc.code)
            try:
                raw = exc.read(16_384)
            except (OSError, http.client.HTTPException):
                raw = b""
            finally:
                exc.close()
        try:
            payload = json.loads(raw)
        except (ValueError, UnicodeError):
            payload = {}
        return status, payload if isinstance(payload, dict) else {}


class TelegramBotClient:
    """A notification sender pinned to the TradingAgents deployment bot."""

    def __init__(
        self,
        *,
        bot_token: str,
        chat_id: str,
        source: str = "notification_api",
        timeout_seconds: float = 20.0,
        max_attempts: int = 4,
        sleep: Callable[[float], None] = time.sleep,
        opener: Callable[..., Any] | None = None,
    ) -> None:
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,47}", source):
            raise TelegramNotSent("Telegram notification source is invalid.", code="TELEGRAM_SOURCE_INVALID")
        self._source = source
        self._scope = "explicit"
        self._chat_id = private_chat_id(chat_id)
        self._chat_verified = False
        self._chat_lock = threading.Lock()
        self._api = TelegramBotApi(
            bot_token=bot_token, expected_bot_id=TRADINGAGENTS_TELEGRAM_BOT_ID,
            timeout_seconds=timeout_seconds, max_attempts=max_attempts, sleep=sleep, opener=opener,
        )

    @classmethod
    def from_env(
        cls,
        *,
        source: str,
        scope: TelegramScope = "project",
        environ: Mapping[str, str] | None = None,
        **transport_options: Any,
    ) -> TelegramBotClient:
        credentials = resolve_telegram_credentials(scope=scope, environ=environ)
        client = cls(
            bot_token=credentials.bot_token, chat_id=credentials.chat_id, source=source, **transport_options,
        )
        client._scope = credentials.scope
        return client

    @property
    def chat_id(self) -> str:
        return self._chat_id

    @property
    def receipt_metadata(self) -> dict[str, Any]:
        return {
            "telegram_project": "TradingAgents",
            "telegram_source": self._source,
            "telegram_scope": self._scope,
            "telegram_bot_id": self._api.bot_id,
        }

    def ensure_private_chat(self) -> None:
        with self._chat_lock:
            if self._chat_verified:
                return
            result = self._api.request("getChat", {"chat_id": self.chat_id})
            if (not isinstance(result, dict) or type(result.get("id")) is not int
                    or result["id"] != int(self.chat_id) or result.get("type") != "private"):
                raise TelegramNotSent(
                    "Telegram getChat did not verify the configured private destination.",
                    code="TELEGRAM_DESTINATION_MISMATCH",
                )
            self._chat_verified = True

    def send_message(
        self,
        text: str,
        *,
        buttons: Sequence[Sequence[dict[str, str]]] | None = None,
        delivery_id: str | None = None,
        conservative: bool = True,
    ) -> int:
        if not conservative:
            raise TelegramNotSent("Telegram requires a verified receipt for retry decisions.",
                                  code="TELEGRAM_UNSAFE_RETRY")
        if not text or len(text) > 4_096:
            raise TelegramNotSent(
                "Telegram message text is empty or exceeds 4096 characters.", code="TELEGRAM_MESSAGE_INVALID",
            )
        safe_id = hashlib.sha256(delivery_id.encode("utf-8")).hexdigest()[:24] if delivery_id else uuid.uuid4().hex
        payload: dict[str, Any] = {
            "chat_id": self.chat_id,
            "text": text,
            "disable_web_page_preview": True,
            "protect_content": True,
        }
        if buttons:
            payload["reply_markup"] = {"inline_keyboard": [list(row) for row in buttons]}
        try:
            self.ensure_private_chat()
            result = self._api.request("sendMessage", payload)
            message_id = result.get("message_id") if isinstance(result, dict) else None
            chat = result.get("chat") if isinstance(result, dict) else None
            if (type(message_id) is not int or message_id <= 0 or not isinstance(chat, dict)
                    or type(chat.get("id")) is not int or chat["id"] != int(self.chat_id)
                    or chat.get("type") != "private"):
                raise TelegramDeliveryUnknown(
                    "Telegram receipt did not verify the message and its private destination.",
                    code="TELEGRAM_RECEIPT_UNVERIFIED",
                )
        except NotificationError as exc:
            _LOGGER.warning(
                "Telegram project=TradingAgents source=%s scope=%s bot_id=%s delivery_id=%s outcome=%s",
                self._source, self._scope, self._api.bot_id, safe_id, exc.code,
            )
            raise
        _LOGGER.info(
            "Telegram project=TradingAgents source=%s scope=%s bot_id=%s delivery_id=%s message_id=%s",
            self._source, self._scope, self._api.bot_id, safe_id, message_id,
        )
        return message_id

    def read_updates(self, *, offset: int | None, limit: int = 50) -> Any:
        """Get command updates using the existing verified private receiver."""
        if self._source != "private_commands" or self._scope != "project":
            raise TelegramNotSent("Telegram receiver scope is not authorized.", code="TELEGRAM_RECEIVER_SCOPE")
        self.ensure_private_chat()
        return self._api.request("getUpdates", update_parameters(offset, limit, ["message"]))


def update_parameters(offset: int | None, limit: int, allowed_updates: list[str]) -> dict[str, Any]:
    payload: dict[str, Any] = {"timeout": 0, "limit": min(max(limit, 1), 100), "allowed_updates": allowed_updates}
    if offset is not None:
        payload["offset"] = offset
    return payload


def _definite_connection_failure(reason: Any) -> bool:
    return isinstance(reason, (ConnectionRefusedError, socket.gaierror)) or (
        isinstance(reason, OSError) and reason.errno in {errno.ENETUNREACH, errno.EHOSTUNREACH, errno.ENETDOWN}
    )


def _retry_after(payload: dict[str, Any]) -> float | None:
    parameters = payload.get("parameters")
    value = parameters.get("retry_after") if isinstance(parameters, dict) else None
    if type(value) in (int, float) and 0 <= value <= 2 ** 31 - 1 and math.isfinite(value):
        return float(value)
    return None
