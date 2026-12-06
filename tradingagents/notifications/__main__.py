from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from .telegram import (
    AtomicNotificationLedger,
    DEFAULT_FAILURE_INCIDENT_COOLDOWN_MINUTES,
    GitHubActionsClient,
    NotificationError,
    TelegramBotClient,
    compose_notification,
    notification_event_key,
    notification_incident_key,
)
from .telegram_transport import TelegramScope


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Inspect workflows and send TradingAgents Telegram notifications.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    inspect_parser = subparsers.add_parser("inspect")
    _add_upstream_arguments(inspect_parser)
    inspect_parser.add_argument("--github-output", type=Path)

    local_parser = subparsers.add_parser("notify-local")
    local_parser.add_argument("--local-event-id", required=True)
    local_parser.add_argument("--archive-dir", type=Path, required=True)
    local_parser.add_argument("--state-dir", type=Path, required=True)
    local_parser.add_argument("--dry-run", action="store_true")
    local_parser.add_argument("--telegram-scope", choices=("project", "deployment"), default="project")

    receiver_parser = subparsers.add_parser("receive-once", help="Handle allowlisted private Telegram commands once.")
    receiver_parser.add_argument("--state-dir", type=Path, required=True)

    notify_parser = subparsers.add_parser("notify")
    _add_upstream_arguments(notify_parser)
    notify_parser.add_argument("--archive-dir", type=Path, required=True)
    notify_parser.add_argument("--ledger-path", type=Path, required=True)
    notify_parser.add_argument(
        "--public-base-url",
        default="https://nornen0202.github.io/TradingAgents",
    )
    notify_parser.add_argument("--dry-run", action="store_true")
    notify_parser.add_argument("--cards-only", action="store_true")
    notify_parser.add_argument("--telegram-scope", choices=("project", "deployment"), default="project")
    notify_parser.add_argument(
        "--failure-incident-cooldown-minutes",
        type=int,
        default=DEFAULT_FAILURE_INCIDENT_COOLDOWN_MINUTES,
    )
    return parser


def _add_upstream_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--repository", default=os.getenv("GITHUB_REPOSITORY", ""))
    parser.add_argument("--upstream-run-id", type=int, required=True)


def _inspect(args: argparse.Namespace) -> dict[str, Any]:
    token = os.getenv("GH_TOKEN", "") or os.getenv("GITHUB_TOKEN", "")
    context = GitHubActionsClient(repository=args.repository, token=token).inspect_run(args.upstream_run_id)
    if args.github_output:
        outputs = {
            "workflow_name": context["workflow_name"],
            "conclusion": context["conclusion"],
            "should_notify": str(bool(context["should_notify"])).lower(),
            "reason": context["reason"],
        }
        with args.github_output.open("a", encoding="utf-8") as handle:
            for key, value in outputs.items():
                handle.write(f"{key}={value}\n")
    return context


def _notify(args: argparse.Namespace) -> dict[str, Any]:
    token = os.getenv("GH_TOKEN", "") or os.getenv("GITHUB_TOKEN", "")
    context = GitHubActionsClient(repository=args.repository, token=token).inspect_run(args.upstream_run_id)
    if not context["should_notify"]:
        return {"status": "SKIP", "reason": context["reason"], "upstream_run_id": args.upstream_run_id}

    chunks, buttons, composition = compose_notification(
        context,
        archive_dir=args.archive_dir,
        public_base_url=args.public_base_url,
        cards_only=args.cards_only,
    )
    if not chunks:
        return {
            "status": "SKIP",
            "reason": "no_private_action_cards",
            "upstream_run_id": args.upstream_run_id,
        }
    source = "workflow_action_cards" if args.cards_only else "workflow_completion"
    scope: TelegramScope = args.telegram_scope
    client = None if args.dry_run else TelegramBotClient.from_env(source=source, scope=scope)
    chat_id = client.chat_id if client else ""
    event_key = notification_event_key(
        repository=args.repository,
        upstream_run_id=args.upstream_run_id,
        conclusion=context["conclusion"],
        chat_id=chat_id,
    )
    if args.cards_only:
        event_key = f"{event_key}-cards"
    incident_key = ""
    if not args.cards_only:
        incident_key = notification_incident_key(
            repository=args.repository,
            failure_fingerprint=str(context.get("failure_fingerprint") or ""),
            chat_id=chat_id,
        )
    if args.dry_run:
        return {
            "status": "DRY_RUN",
            "event_key": event_key,
            "chunk_count": len(chunks),
            "chunk_lengths": [len(chunk) for chunk in chunks],
            "button_count": sum(len(row) for row in buttons),
            "incident_key": incident_key or None,
            **composition,
        }

    assert client is not None
    client.ensure_private_chat()
    ledger = AtomicNotificationLedger(args.ledger_path)
    receipt_metadata = {
        "repository": args.repository,
        "upstream_run_id": args.upstream_run_id,
        "workflow_name": context["workflow_name"],
        "conclusion": context["conclusion"],
        **composition,
        **client.receipt_metadata,
    }
    result = ledger.deliver(
        event_key=event_key,
        chunks=chunks,
        buttons=buttons,
        sender=lambda text, keyboard: client.send_message(text, buttons=keyboard, delivery_id=event_key),
        receipt_metadata=receipt_metadata,
        incident_key=incident_key or None,
        incident_cooldown_seconds=max(
            0,
            int(args.failure_incident_cooldown_minutes),
        )
        * 60,
        prevent_ambiguous_retries=True,
    )
    return {**result, "chunk_count": len(chunks), **composition, **client.receipt_metadata}


def main() -> int:
    args = _parser().parse_args()
    try:
        if args.command == "notify-local":
            from .local import notify
            result = notify(args.local_event_id, args.archive_dir, args.state_dir, dry_run=args.dry_run,
                            telegram_scope=args.telegram_scope)
        elif args.command == "receive-once":
            from .telegram_receiver import receive_private_commands_once
            result = receive_private_commands_once(args.state_dir / "notifications" / "telegram-updates")
        else:
            result = _inspect(args) if args.command == "inspect" else _notify(args)
    except NotificationError as exc:
        print(json.dumps({"status": "ERROR", "error": str(exc), "error_code": exc.code,
                          **({"retry_after": exc.retry_after} if exc.retry_after is not None else {})},
                         ensure_ascii=False))
        return 2
    # Result objects intentionally contain no bot token, chat ID, message body,
    # or personal strategy URL.
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
