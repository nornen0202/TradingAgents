from __future__ import annotations

from datetime import datetime, timedelta, timezone
import io
import json
import urllib.error

import pytest

from tradingagents.atomic_io import interprocess_file_lock
from tradingagents.external import prism_telegram_bot
from tradingagents.external.prism_telegram_common import PrismTelegramRuntimeConfig
from tradingagents.notifications import local
from tradingagents.notifications.telegram import AtomicNotificationLedger
from tradingagents.notifications.telegram_cursor import TelegramUpdateCursor
from tradingagents.notifications.telegram_receiver import receive_private_commands_once
from tradingagents.notifications.telegram_transport import (
    TRADINGAGENTS_TELEGRAM_BOT_ID as BOT_ID,
    NotificationError,
    TelegramBotApi,
    TelegramBotClient,
    TelegramDeliveryUnknown,
    TelegramNotSent,
)


CHAT_ID = 25981234
TOKEN = f"{BOT_ID}:fixture-private-token"
OTHER_TOKEN = "8877491087:fixture-unrelated-project"
PROJECT = {
    "TRADINGAGENTS_TELEGRAM_BOT_TOKEN": TOKEN,
    "TRADINGAGENTS_TELEGRAM_NOTIFICATION_CHAT_ID": str(CHAT_ID),
}


class Response:
    status = 200

    def __init__(self, result):
        self.result = result

    def read(self):
        return json.dumps({"ok": True, "result": self.result}).encode()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def _scripted_opener(*, bot_id=BOT_ID, chat_id=CHAT_ID, get_updates=None, send=None):
    calls = []

    def opener(request, *, timeout):
        method = request.full_url.rsplit("/", 1)[-1]
        payload = json.loads(request.data)
        calls.append((method, payload))
        if method == "getMe":
            return Response({"id": bot_id, "is_bot": True})
        if method == "getChat":
            return Response({"type": "private", "id": chat_id})
        if method == "getUpdates":
            return Response(get_updates(payload))
        if send:
            send(request)
        return Response({"message_id": 19, "chat": {"type": "private", "id": chat_id}})

    return opener, calls


def test_scoped_credentials_ignore_other_project_and_cross_scope_environment():
    generic = {"TELEGRAM_BOT_TOKEN": OTHER_TOKEN, "TELEGRAM_NOTIFICATION_CHAT_ID": "8"}
    remote = {key.replace("TRADINGAGENTS", "DEPLOYMENT"): value for key, value in PROJECT.items()}
    opener, calls = _scripted_opener()
    for scope, env in (("project", generic), ("project", remote | generic), ("deployment", PROJECT | generic)):
        with pytest.raises(TelegramNotSent, match="required"):
            TelegramBotClient.from_env(source="test_notice", scope=scope, environ=env, opener=opener)
    for scope, env in (("project", PROJECT | remote | generic), ("deployment", remote | generic)):
        client = TelegramBotClient.from_env(source="test_notice", scope=scope, environ=env, opener=opener)
        assert client.send_message("test") == 19
        assert client.receipt_metadata == {
            "telegram_project": "TradingAgents", "telegram_source": "test_notice",
            "telegram_scope": scope, "telegram_bot_id": BOT_ID,
        }
    assert [method for method, _ in calls] == ["getMe", "getChat", "sendMessage"] * 2


def test_legacy_env_requires_explicit_recipient_and_never_mixes_scope():
    generic = {"TELEGRAM_BOT_TOKEN": TOKEN, "TELEGRAM_NOTIFICATION_CHAT_ID": str(CHAT_ID)}
    opt_in = {"TRADINGAGENTS_TELEGRAM_ALLOW_LEGACY_ENV": "1",
              "TRADINGAGENTS_TELEGRAM_LEGACY_ALLOWED_CHAT_ID": str(CHAT_ID)}
    opener, calls = _scripted_opener()
    with pytest.raises(TelegramNotSent):
        TelegramBotClient.from_env(source="test_notice", environ=generic, opener=opener)
    with pytest.raises(TelegramNotSent):
        TelegramBotClient.from_env(
            source="test_notice", environ=generic | opt_in | {"TELEGRAM_NOTIFICATION_CHAT_ID": "8"}, opener=opener,
        )
    with pytest.raises(TelegramNotSent):
        TelegramBotClient.from_env(
            source="test_notice", environ=generic | opt_in | {"TRADINGAGENTS_TELEGRAM_BOT_TOKEN": TOKEN}, opener=opener,
        )
    with pytest.raises(TelegramNotSent):
        TelegramBotClient.from_env(
            source="test_notice", environ=generic | opt_in | {"TRADINGAGENTS_TELEGRAM_BOT_TOKEN": ""}, opener=opener,
        )
    assert not calls
    client = TelegramBotClient.from_env(source="test_notice", environ=generic | opt_in, opener=opener)
    assert client.send_message("legacy") == 19
    assert client.receipt_metadata["telegram_scope"] == "legacy"


def test_token_prefix_and_get_me_and_get_chat_all_fail_closed(caplog):
    opener, calls = _scripted_opener(bot_id=8877491087)
    with pytest.raises(TelegramNotSent) as wrong_prefix:
        TelegramBotClient.from_env(
            source="test_notice", environ=PROJECT | {"TRADINGAGENTS_TELEGRAM_BOT_TOKEN": OTHER_TOKEN}, opener=opener,
        )
    assert wrong_prefix.value.code == "TELEGRAM_BOT_MISMATCH"
    assert not calls

    client = TelegramBotClient.from_env(source="test_notice", environ=PROJECT, opener=opener)
    with pytest.raises(TelegramNotSent) as wrong_identity:
        client.send_message("private account fixture")
    assert wrong_identity.value.code == "TELEGRAM_BOT_MISMATCH"
    assert [method for method, _ in calls] == ["getMe"]

    opener, calls = _scripted_opener(chat_id=8)
    client = TelegramBotClient.from_env(source="test_notice", environ=PROJECT, opener=opener)
    with pytest.raises(TelegramNotSent) as wrong_chat:
        client.send_message("private account fixture")
    assert wrong_chat.value.code == "TELEGRAM_DESTINATION_MISMATCH"
    assert [method for method, _ in calls] == ["getMe", "getChat"]
    assert TOKEN not in caplog.text and str(CHAT_ID) not in caplog.text and "private account fixture" not in caplog.text


@pytest.mark.parametrize(("status", "code"), [
    (401, "TELEGRAM_UNAUTHORIZED"), (403, "TELEGRAM_FORBIDDEN"), (409, "TELEGRAM_CONFLICT"),
])
def test_sanitized_http_rejection_codes(status, code, caplog):
    def reject(request):
        body = io.BytesIO(json.dumps({"ok": False, "description": f"fixture {request.full_url} {CHAT_ID}"}).encode())
        raise urllib.error.HTTPError(request.full_url, status, TOKEN, {}, body)

    opener, calls = _scripted_opener(send=reject)
    client = TelegramBotClient.from_env(source="test_notice", environ=PROJECT, opener=opener)
    with pytest.raises(TelegramNotSent) as failure:
        client.send_message("fixture")
    assert failure.value.code == code
    assert [method for method, _ in calls] == ["getMe", "getChat", "sendMessage"]
    assert TOKEN not in str(failure.value) + caplog.text
    assert str(CHAT_ID) not in str(failure.value) + caplog.text


def test_rate_limit_window_is_saved_in_ledger_across_restarts(tmp_path):
    def rejected(request):
        body = io.BytesIO(b'{"ok": false, "parameters": {"retry_after": 90}}')
        raise urllib.error.HTTPError(request.full_url, 429, "fixture", {}, body)

    opener, calls = _scripted_opener(send=rejected)
    client = TelegramBotClient.from_env(
        source="test_notice", environ=PROJECT, opener=opener, sleep=lambda _: pytest.fail("Retry must be deferred"),
    )
    start = datetime(2026, 12, 7, tzinfo=timezone.utc)
    now = start
    path = tmp_path / "ledger.json"
    options = dict(event_key="retry-1", chunks=["fixture"], buttons=None, receipt_metadata={},
                   prevent_ambiguous_retries=True)
    with pytest.raises(TelegramNotSent) as rejection:
        AtomicNotificationLedger(path, clock=lambda: now).deliver(
            sender=lambda text, _: client.send_message(text), **options,
        )
    assert rejection.value.retry_after == 90
    assert len([method for method, _ in calls if method == "sendMessage"]) == 1
    now = start + timedelta(seconds=89)
    with pytest.raises(TelegramNotSent) as delayed:
        AtomicNotificationLedger(path, clock=lambda: now).deliver(
            sender=lambda *_: pytest.fail("Premature retry"), **options,
        )
    assert delayed.value.retry_after == 1
    now = start + timedelta(seconds=90)
    assert AtomicNotificationLedger(path, clock=lambda: now).deliver(sender=lambda *_: 19, **options)["status"] == "SENT"


def test_unverified_recipient_in_send_receipt_is_ambiguous_without_retry():
    opener, calls = _scripted_opener()

    def bad_receipt(request, *, timeout):
        response = opener(request, timeout=timeout)
        if request.full_url.endswith("/sendMessage"):
            return Response({"message_id": 19, "chat": {"id": 8, "type": "private"}})
        return response

    client = TelegramBotClient.from_env(source="test_notice", environ=PROJECT, opener=bad_receipt)
    with pytest.raises(TelegramDeliveryUnknown) as error:
        client.send_message("fixture")
    assert error.value.code == "TELEGRAM_RECEIPT_UNVERIFIED"
    assert [method for method, _ in calls] == ["getMe", "getChat", "sendMessage"]


def test_local_workflow_timeout_quarantines_delivery_across_processes(tmp_path, monkeypatch):
    def timeout(request):
        raise TimeoutError(f"fixture {request.full_url}")

    opener, calls = _scripted_opener(send=timeout)
    factory = TelegramBotClient.from_env
    scopes = []

    def from_env(*, source, scope):
        scopes.append((source, scope))
        return factory(source=source, scope="project", environ=PROJECT, opener=opener)

    monkeypatch.setattr(TelegramBotClient, "from_env", from_env)
    key = local.queue_failure(tmp_path, stage="analysis", source_key="fixture", error_type="TestFailure",
                              finished_at=datetime.now(timezone.utc).isoformat())
    result = local.notify(key, tmp_path, tmp_path, telegram_scope="deployment")
    assert result["status"] == "DELIVERY_UNKNOWN"
    assert local.notify(key, tmp_path, tmp_path, telegram_scope="deployment") == result
    assert scopes == [("local_automation_failure", "deployment")]
    assert [method for method, _ in calls] == ["getMe", "getChat", "sendMessage"]
    assert TOKEN not in json.dumps(result)


def _command(update_id, content, *, chat_id=CHAT_ID, user_id=CHAT_ID, chat_type="private", bot=False):
    return {"update_id": update_id, "message": {"text": content, "chat": {"type": chat_type, "id": chat_id},
                                                "from": {"id": user_id, "is_bot": bot}}}


def test_private_receiver_only_replies_to_allowlisted_read_only_commands(tmp_path, monkeypatch):
    updates = [
        _command(801, "/status", chat_id=8), _command(802, "/status", user_id=8),
        _command(803, "/status", chat_type="group"), _command(804, "/status", bot=True),
        _command(805, "/order"), _command(806, "/help"), _command(807, "/status"),
    ]
    opener, calls = _scripted_opener(get_updates=lambda _: updates)
    factory = TelegramBotClient.from_env
    monkeypatch.setattr(TelegramBotClient, "from_env", lambda **kwargs: factory(opener=opener, **kwargs))
    owner_config = PROJECT | {"TRADINGAGENTS_TELEGRAM_RECEIVER_ENABLED": "1",
                              "TRADINGAGENTS_TELEGRAM_RECEIVER_USER_ID": str(CHAT_ID)}
    legacy = tmp_path / "telegram-offset.json"
    legacy.write_text('{"last_update_id": 50000}', encoding="utf-8")
    assert receive_private_commands_once(tmp_path, environ=PROJECT) == {"status": "DISABLED"}
    assert not calls
    cursor = TelegramUpdateCursor(tmp_path, owner="private_commands", bot_id=BOT_ID)
    with interprocess_file_lock(cursor.lock_path, timeout=0):
        with pytest.raises(NotificationError, match="active owner"):
            receive_private_commands_once(tmp_path, environ=owner_config)
    assert not calls
    assert receive_private_commands_once(tmp_path, environ=owner_config)["replies"] == 2
    assert receive_private_commands_once(tmp_path, environ=owner_config)["replies"] == 0
    get_updates = [payload for method, payload in calls if method == "getUpdates"]
    assert "offset" not in get_updates[0] and get_updates[1]["offset"] == 808
    assert cursor.read()["last_update_id"] == 807
    texts = [payload["text"] for method, payload in calls if method == "sendMessage"]
    assert len(texts) == 2 and all("/order" not in reply for reply in texts)
    assert str(BOT_ID) in texts[1]


def test_prism_poller_ignores_generic_and_rejects_notification_bot(tmp_path, monkeypatch):
    cfg = PrismTelegramRuntimeConfig(enabled=True, mode="bot_api")
    monkeypatch.delenv("PRISM_TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", TOKEN)
    collect = prism_telegram_bot.collect_bot_api_messages
    monkeypatch.setattr(prism_telegram_bot, "TelegramBotApi", lambda **_: pytest.fail("Unexpected PRISM transport"))
    assert collect(cfg).warnings == ("telegram_bot_token_missing",)
    monkeypatch.setenv("PRISM_TELEGRAM_BOT_TOKEN", TOKEN)
    monkeypatch.setenv("PRISM_TELEGRAM_BOT_POLLER_ENABLED", "1")
    monkeypatch.setenv("PRISM_TELEGRAM_BOT_ID", str(BOT_ID))
    monkeypatch.setenv("PRISM_TELEGRAM_BOT_STATE_DIR", str(tmp_path))
    assert collect(cfg).warnings == ("telegram_prism_bot_identity_invalid",)


def test_prism_receives_only_eligible_channel_posts_and_restarts_from_bot_offset(tmp_path, monkeypatch):
    prism_id = 1272700123
    posted = int(datetime.now(timezone.utc).timestamp()) - 3
    post = {"message_id": 21, "date": posted, "text": "fixture", "chat": {"type": "channel", "username": "testsource"}}
    incoming = [
        {"update_id": 101, "channel_post": post},
        {"update_id": 102, "channel_post": post | {"date": posted + 86_400}},
        {"update_id": 103, "channel_post": post | {"chat": {"type": "channel", "username": "other"}}},
        {"update_id": 104, "channel_post": post | {"date": None}},
        {"update_id": 105, "channel_post": post | {"date": "invalid"}},
        {"update_id": 106, "message": post},
    ]
    opener, calls = _scripted_opener(bot_id=prism_id, get_updates=lambda payload: [] if "offset" in payload else incoming)
    monkeypatch.setattr(prism_telegram_bot, "TelegramBotApi", lambda **kwargs: TelegramBotApi(opener=opener, **kwargs))
    monkeypatch.setenv("PRISM_TELEGRAM_BOT_TOKEN", f"{prism_id}:fixture")
    monkeypatch.setenv("PRISM_TELEGRAM_BOT_ID", str(prism_id))
    monkeypatch.setenv("PRISM_TELEGRAM_BOT_STATE_DIR", str(tmp_path))
    monkeypatch.setenv("PRISM_TELEGRAM_BOT_POLLER_ENABLED", "1")
    other = TelegramUpdateCursor(tmp_path, owner="private_commands", bot_id=BOT_ID)
    other.advance(50000, now=datetime.now(timezone.utc))
    cfg = PrismTelegramRuntimeConfig(enabled=True, mode="bot_api", channel="testsource")
    collect = prism_telegram_bot.collect_bot_api_messages
    assert [message.message_id for message in collect(cfg).messages] == ["21"]
    assert [message.message_id for message in collect(cfg).messages] == ["21"]
    assert [(payload.get("offset"), payload["allowed_updates"]) for method, payload in calls if method == "getUpdates"] == [
        (None, ["channel_post"]), (107, ["channel_post"]),
    ]
    cursor = TelegramUpdateCursor(tmp_path, owner="prism_channel", bot_id=prism_id)
    assert cursor.read()["last_update_id"] == 106
    assert other.read()["last_update_id"] == 50000
