from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json

import pytest

from tradingagents.execution.policy_history import main, policy_sha256, record_policy_change
from tradingagents.execution.prism_autotrader import load_autotrader_policy


SEASON = "2026-11-16T08:00:00+09:00"
NOW = datetime(2026, 12, 3, 1, 0, tzinfo=timezone.utc)


@pytest.fixture
def enabled(tmp_path):
    path = tmp_path / "autotrader" / "enabled.json"
    path.parent.mkdir()
    path.write_text(json.dumps({"enabled": True, "season_started_at": SEASON, "live_orders_confirmed": True}),
                    encoding="utf-8")
    return path


def test_hash_matches_the_replay_manifest_method(enabled):
    policy = load_autotrader_policy(enabled.parent)
    data = {k: v for k, v in asdict(policy).items() if k != "live_orders_confirmed"}
    expected = hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode("utf-8")).hexdigest()

    assert policy_sha256(enabled) == expected


def test_live_order_flag_and_unknown_keys_do_not_change_the_hash(enabled):
    before = policy_sha256(enabled)
    raw = json.loads(enabled.read_text(encoding="utf-8"))
    raw.update(live_orders_confirmed=False, note="operator comment")
    enabled.write_text(json.dumps(raw), encoding="utf-8")

    assert policy_sha256(enabled) == before


def test_first_record_anchors_the_season_and_repeat_is_a_no_op(enabled, tmp_path):
    history = tmp_path / "policy-history.json"

    first = record_policy_change(enabled, history, now=NOW)
    again = record_policy_change(enabled, history, now=NOW)

    assert first["status"] == "RECORDED"
    assert datetime.fromisoformat(first["entry"]["effective_at"]) == datetime.fromisoformat(SEASON)
    assert again["status"] == "UNCHANGED"
    assert len(json.loads(history.read_text(encoding="utf-8"))["changes"]) == 1


def test_changed_policy_is_appended_at_now(enabled, tmp_path):
    history = tmp_path / "policy-history.json"
    record_policy_change(enabled, history, now=NOW)
    raw = json.loads(enabled.read_text(encoding="utf-8"))
    raw["enabled"] = False
    enabled.write_text(json.dumps(raw), encoding="utf-8")

    result = record_policy_change(enabled, history, now=NOW)

    changes = json.loads(history.read_text(encoding="utf-8"))["changes"]
    assert result["status"] == "RECORDED"
    assert [row["effective_at"] for row in changes] == [changes[0]["effective_at"], NOW.isoformat()]
    assert changes[1]["policy_hash"] == policy_sha256(enabled) != changes[0]["policy_hash"]


def test_market_scoped_history_is_kept_separate(enabled, tmp_path):
    history = tmp_path / "policy-history.json"
    assert record_policy_change(enabled, history, market="KR", now=NOW)["status"] == "RECORDED"
    assert record_policy_change(enabled, history, market="US", now=NOW)["status"] == "RECORDED"
    assert record_policy_change(enabled, history, market="KR", now=NOW)["status"] == "UNCHANGED"


def test_cli_rejects_naive_effective_time(enabled, tmp_path, capsys):
    with pytest.raises(SystemExit):
        main(["record", "--enabled-json", str(enabled), "--history", str(tmp_path / "h.json"),
              "--effective-at", "2026-12-03T10:00:00"])
    assert not (tmp_path / "h.json").exists()


def test_cli_prints_hash(enabled, capsys):
    assert main(["hash", "--enabled-json", str(enabled)]) == 0
    assert capsys.readouterr().out.strip() == policy_sha256(enabled)
