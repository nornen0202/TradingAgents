"""Halt drill on fake VTS brokers: each of the three HALT paths, created only under tmp dirs.

With a HALT present no new order is sent, reconciliation and cancellation of open demo orders
keep running, and removing the HALT resumes the lane. The operator procedure is in
Docs/vts_roundtrips_ko.md. Nothing here touches an operating state directory.
"""
from datetime import timedelta
import json
import sqlite3

import pytest

from tests.execution.test_prism_vts_candidate_path import NormalCli, follow, read
from tradingagents.atomic_io import atomic_write_json
from tradingagents.execution.kis_demo import RequestPacer

HALT_PATHS = ("strategy", "validation", "autotrader")
HALT_BLOCKER = {"strategy": "HALTED", "validation": "HALTED", "autotrader": "PRISM_CANDIDATE_HALTED"}


@pytest.fixture(params=["KR", "US"])
def cli(tmp_path, monkeypatch, request):
    return NormalCli(tmp_path, monkeypatch, request.param)


def halt_file(cli, which):
    directory = {"strategy": cli.h.root, "validation": cli.h.validation, "autotrader": cli.lane}[which]
    return directory / "HALT"


def create_halt(cli, which, tmp_path):
    path = halt_file(cli, which)
    assert tmp_path.resolve() in path.resolve().parents  # never an operating state directory
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()
    return path


def no_new_order(cli, count=0):
    return len(cli.h.orders) == count and len(cli.prepared_at_wire) == count


@pytest.mark.parametrize("which", HALT_PATHS)
def test_halt_blocks_new_orders_and_removing_it_resumes(cli, tmp_path, which):
    h = cli.h
    follow(cli)
    cli.source("production-full", action="WAIT")
    halt = create_halt(cli, which, tmp_path)
    halted = cli.run("strategy-kis")
    assert halted["status"] == "BLOCKED" and HALT_BLOCKER[which] in halted["blockers"], halted
    assert no_new_order(cli) and not cli.fill_events()
    assert not [method for method, url in h.calls if method == "POST" and not url.endswith("tokenP")]
    halt.unlink()
    h.now += timedelta(seconds=20)
    resumed = cli.run("strategy-kis")
    assert resumed["orders"][0]["status"] == "ACKNOWLEDGED" and resumed["orders"][0]["quantity"] == 1, resumed
    assert HALT_BLOCKER[which] not in resumed["blockers"]
    assert len(h.orders) == 1 and h.orders["1"]["side"] == "BUY"


@pytest.mark.parametrize("which", HALT_PATHS)
def test_halt_still_cancels_an_open_order_and_confirms_the_cancel(cli, tmp_path, which):
    h = cli.h
    follow(cli)
    cli.source("production-full", action="WAIT")
    assert cli.run("strategy-kis")["orders"][0]["status"] == "ACKNOWLEDGED"
    halt = create_halt(cli, which, tmp_path)
    h.now += timedelta(seconds=10)
    halted = cli.run("strategy-kis")
    assert HALT_BLOCKER[which] in halted["blockers"], halted
    assert halted["orders"][0]["status"] == "OPEN" and halted["orders"][0]["cancel_status"] == "ACKNOWLEDGED"
    assert h.orders["1"]["cancelled"] is True and len(h.orders) == 1  # a cancel, not a new order
    h.now += timedelta(seconds=10)
    final = cli.run("strategy-kis")
    assert final["orders"][0]["status"] == "CANCELLED" and final["orders"][0]["cancel_status"] == "CONFIRMED"
    assert final["owned"][h.ticker] == 0 and len(h.orders) == 1
    halt.unlink()
    h.now += timedelta(seconds=10)
    resumed = cli.run("strategy-kis")
    # The halt no longer blocks. The candidate was already consumed by the cancelled order, so the
    # lane resumes (ACTIVE, no halt blocker) without resubmitting it.
    assert HALT_BLOCKER[which] not in resumed["blockers"] and resumed["status"] == "ACTIVE", resumed
    assert len(h.orders) == 1


@pytest.mark.parametrize("which", HALT_PATHS)
def test_halt_still_reconciles_a_fill_and_resumes_the_protective_exit(cli, tmp_path, which):
    """Characterization: a HALT also holds back the protective exit until it is removed."""
    h = cli.h
    follow(cli)
    baseline = cli.source("production-full", action="WAIT")
    assert cli.run("strategy-kis")["orders"][0]["status"] == "ACKNOWLEDGED"
    h.fill()
    halt = create_halt(cli, which, tmp_path)
    h.now += timedelta(seconds=20)
    halted = cli.run("strategy-kis")
    assert halted["orders"][0]["status"] == "FILLED" and halted["owned"][h.ticker] == 1, halted
    assert HALT_BLOCKER[which] in halted["blockers"] and len(h.orders) == 1

    h.price = round(h.price * 0.90, 2) if h.market == "US" else int(h.price * 0.90)
    h.now += timedelta(seconds=20)
    hold = cli.source("hold-overlay", action="WAIT", parent=baseline)
    bundle = read(hold / "decision_bundle_v2.json")
    bundle["strategy_table"][0]["raw_codes"]["decision_now"] = "HOLD"
    atomic_write_json(hold / "decision_bundle_v2.json", bundle)
    cli.account_cash = 0
    still_halted = cli.run("strategy-kis")
    assert HALT_BLOCKER[which] in still_halted["blockers"] and len(h.orders) == 1, still_halted
    assert [row["side"] for row in h.orders.values()] == ["BUY"]

    halt.unlink()
    h.now += timedelta(seconds=5)
    resumed = cli.run("strategy-kis")
    assert resumed["orders"][-1]["side"] == "SELL" and resumed["orders"][-1]["status"] == "ACKNOWLEDGED", resumed
    assert [row["side"] for row in h.orders.values()] == ["BUY", "SELL"]


@pytest.mark.parametrize("which", HALT_PATHS)
def test_halt_created_during_transport_pacing_is_never_sent(cli, tmp_path, monkeypatch, which):
    """The wire interlock covers all three paths: the HALT appears after the UNKNOWN row is durable."""
    h = cli.h
    follow(cli)
    cli.source("production-full")
    original_wait = RequestPacer.wait

    def wait(pacer):
        original_wait(pacer)
        with sqlite3.connect(cli.journal) as reader:
            if reader.execute("SELECT 1 FROM requests WHERE status='UNKNOWN'").fetchone():
                create_halt(cli, which, tmp_path)

    monkeypatch.setattr(RequestPacer, "wait", wait)
    result = cli.run("strategy-kis")
    assert result["orders"][0]["status"] == "NOT_SENT", result
    assert not h.orders and not cli.fill_events()
    assert halt_file(cli, which).exists()
    receipt = json.loads((cli.h.archive / "paper/kis-strategy-runtime.json").read_bytes())
    assert receipt["markets"][h.market]["orders"][0]["status"] == "NOT_SENT"
