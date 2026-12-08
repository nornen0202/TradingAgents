from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import pytest

from tradingagents.execution.policy_history import main, policy_sha256, record_policy_change
from tradingagents.execution.prism_autotrader import load_autotrader_policy, policy_payload


SEASON = "2026-11-16T08:00:00+09:00"
NOW = datetime(2026, 12, 3, 1, 0, tzinfo=timezone.utc)
MODELS = {"quick_model": "quick-1", "deep_model": "deep-1", "judge_model": "judge-1", "writer_model": "writer-1"}


@pytest.fixture
def enabled(tmp_path):
    path = tmp_path / "autotrader" / "enabled.json"
    path.parent.mkdir()
    path.write_text(json.dumps({"enabled": True, "season_started_at": SEASON, "live_orders_confirmed": True}),
                    encoding="utf-8")
    return path


def test_hash_matches_the_replay_manifest_method(enabled):
    policy = load_autotrader_policy(enabled.parent)
    data = {k: v for k, v in policy_payload(policy).items() if k != "live_orders_confirmed"}
    expected = hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode("utf-8")).hexdigest()

    frozen = json.loads((Path(__file__).parents[1] / "fixtures" / "r5_default_golden.json").read_bytes())
    assert policy_sha256(enabled) == expected == frozen["replay"]["experiment_manifest"]["policy_sha256"]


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


@pytest.mark.parametrize("field", MODELS)
def test_model_only_change_is_recorded_once(enabled, tmp_path, field):
    history = tmp_path / "policy-history.json"
    before = record_policy_change(enabled, history, now=NOW, analysis_models=MODELS)["entry"]
    models = {**MODELS, field: "replacement"}
    after = record_policy_change(enabled, history, now=NOW, analysis_models=models)["entry"]

    assert after["policy_hash"] == policy_sha256(enabled, analysis_models=models) != before["policy_hash"]
    assert after["execution_policy_hash"] == before["execution_policy_hash"] == policy_sha256(enabled)
    assert after["analysis_models"] == models
    assert after["effective_at"] == NOW.isoformat()
    reversed_models = dict(reversed(list(models.items())))
    assert record_policy_change(enabled, history, now=NOW, analysis_models=reversed_models)["status"] == "UNCHANGED"


def test_cli_can_append_model_ids_to_legacy_history(enabled, tmp_path, capsys):
    history = tmp_path / "policy-history.json"
    legacy = record_policy_change(enabled, history, now=NOW)["entry"]
    options = ["--enabled-json", str(enabled), "--quick-model", "quick-1"]

    assert main(["hash", *options]) == 0
    digest = capsys.readouterr().out.strip()
    assert main(["record", *options, "--history", str(history), "--effective-at", NOW.isoformat()]) == 0
    result = json.loads(capsys.readouterr().out)
    entries = json.loads(history.read_text(encoding="utf-8"))["changes"]

    assert "analysis_models" not in legacy
    assert entries == [legacy, result["entry"]]
    assert entries[1]["analysis_models"] == {"quick_model": "quick-1"}
    assert entries[1]["policy_hash"] == digest != legacy["policy_hash"]


def test_record_without_model_ids_does_not_restart_a_model_season(enabled, tmp_path):
    history = tmp_path / "policy-history.json"
    first = record_policy_change(enabled, history, analysis_models={"deep_model": "model-a"})
    again = record_policy_change(enabled, history)
    assert again == {"status": "UNCHANGED", "policy_hash": first["entry"]["policy_hash"]}
    assert len(json.loads(history.read_text(encoding="utf-8"))["changes"]) == 1
