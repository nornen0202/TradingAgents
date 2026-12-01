"""R10: Work and mobile pages are built from one pinned report generation."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.scheduled.test_mobile_investment_site import _packet, _write_valid_work_report
from tradingagents.scheduled.mobile_site import _load_latest_work_report
from tradingagents.work.site import _publish_latest_report


def _two_reports(archive: Path):
    old = _write_valid_work_report(archive, market="kr", event_id="kr:old", source_sha256="source-old",
                                   source_run_id="run-kr", tickers=["SECRET.HOLD", "PUBLIC"])
    new = _write_valid_work_report(archive, market="kr", event_id="kr:new", source_sha256="source-new",
                                   source_run_id="run-kr", tickers=["SECRET.HOLD", "PUBLIC"])
    # latest.json now points at the newer report; the older event is still on disk.
    assert json.loads((archive / "work-reports/kr/latest.json").read_text(encoding="utf-8"))["event_id"] == "kr:new"
    return old, new


def test_report_changes_before_work_stage_uses_pinned_event(tmp_path: Path) -> None:
    archive, site = tmp_path / "archive", tmp_path / "site/work/v1"
    old, new = _two_reports(archive)
    status = _publish_latest_report(root=site, archive_dir=archive, surface="kr", url_prefix="/work/v1",
                                    pinned_work_reports={"kr": old["report_sha256"]})
    published = json.loads((site / "kr/report/latest.json").read_text(encoding="utf-8"))
    assert published["event_id"] == "kr:old" and published["report_sha256"] == old["report_sha256"]
    assert status
    unpinned = tmp_path / "unpinned/work/v1"
    _publish_latest_report(root=unpinned, archive_dir=archive, surface="kr", url_prefix="/work/v1")
    assert json.loads((unpinned / "kr/report/latest.json").read_text(encoding="utf-8"))["event_id"] == "kr:new"


def test_report_changes_between_work_and_mobile_stays_consistent(tmp_path: Path) -> None:
    archive, site = tmp_path / "archive", tmp_path / "site/work/v1"
    old, _new = _two_reports(archive)
    pinned = {"kr": old["report_sha256"]}
    _publish_latest_report(root=site, archive_dir=archive, surface="kr", url_prefix="/work/v1",
                           pinned_work_reports=pinned)
    mobile = _load_latest_work_report(archive, "kr", current_packet=_packet("kr", public=False),
                                      pinned_report_sha256=pinned["kr"])
    work = json.loads((site / "kr/report/latest.json").read_text(encoding="utf-8"))
    assert mobile["event_id"] == work["event_id"] == "kr:old"
    assert mobile["report_id"] == work["report_id"]
    # Without the pin the mobile reader would have followed the mutable pointer.
    assert _load_latest_work_report(archive, "kr")["event_id"] == "kr:new"


def test_unbound_surface_publishes_no_report_until_the_next_cycle(tmp_path: Path) -> None:
    archive, site = tmp_path / "archive", tmp_path / "site/work/v1"
    _two_reports(archive)
    assert _publish_latest_report(root=site, archive_dir=archive, surface="kr", url_prefix="/work/v1",
                                  pinned_work_reports={}) == {}
    assert not (site / "kr/report/latest.json").exists()
    assert _load_latest_work_report(archive, "kr", pinned_report_sha256="") == {}


def test_missing_or_mismatched_pinned_event_fails_the_build(tmp_path: Path) -> None:
    archive, site = tmp_path / "archive", tmp_path / "site/work/v1"
    old, _new = _two_reports(archive)
    with pytest.raises(ValueError, match="missing"):
        _publish_latest_report(root=site, archive_dir=archive, surface="kr", url_prefix="/work/v1",
                               pinned_work_reports={"kr": "f" * 64})
    wrong = archive / "work-reports/kr/events" / f"{'e' * 64}.json"
    wrong.write_bytes((archive / "work-reports/kr/events" / f"{old['report_sha256']}.json").read_bytes())
    with pytest.raises(ValueError, match="does not match"):
        _publish_latest_report(root=site, archive_dir=archive, surface="kr", url_prefix="/work/v1",
                               pinned_work_reports={"kr": "e" * 64})
    assert _load_latest_work_report(archive, "kr", pinned_report_sha256="e" * 64) == {}
