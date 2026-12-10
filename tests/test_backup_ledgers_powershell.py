from contextlib import closing
from datetime import date, timedelta
from pathlib import Path
import hashlib
import json
import shutil
import sqlite3
import subprocess
import sys
import threading
import time

import pytest


SCRIPT = Path(__file__).parents[1] / "tools/backup_ledgers.ps1"
pytestmark = pytest.mark.skipif(not shutil.which("powershell.exe"), reason="Windows PowerShell required")
TOKEN_SECRET = b'{"access_token":"fixture-secret-value-0123456789"}'


@pytest.fixture
def roots(tmp_path):
    archive = tmp_path / "archive # fixture"
    state = tmp_path / "state fixture"
    backup = tmp_path / "backup fixture"
    (archive / "paper").mkdir(parents=True)
    lane = state / "autotrader"
    lane.mkdir(parents=True)
    (lane / "enabled.json").write_bytes(b'{"enabled":false}\r\n')
    (lane / "policy-history.json").write_bytes(b'{"changes":[]}\n')
    return archive, state, backup


def _command(roots):
    archive, state, backup = roots
    return ["powershell.exe", "-NoProfile", "-NonInteractive", "-File", str(SCRIPT),
            "-ArchiveRoot", str(archive), "-StateRoot", str(state), "-BackupRoot", str(backup),
            "-PythonPath", sys.executable]


def _run(roots):
    return subprocess.run(_command(roots), capture_output=True, text=True, timeout=60)


def _daily(root, days_ago=0):
    return root / f"ledgers-{date.today() - timedelta(days=days_ago)}"


def _ledger(path, rows=("committed",)):
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as writer:
        writer.execute("CREATE TABLE fixture (value TEXT)")
        writer.executemany("INSERT INTO fixture VALUES (?)", [(row,) for row in rows])
        writer.commit()


def _rows(path):
    with closing(sqlite3.connect(path)) as saved:
        assert saved.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        return [row for (row,) in saved.execute("SELECT value FROM fixture")]


def _tree(path):
    return {item.relative_to(path).as_posix(): item.read_bytes()
            for item in sorted(path.rglob("*")) if item.is_file()}


def _files(path):
    return {item.relative_to(path).as_posix() for item in path.rglob("*") if item.is_file()}


def _junction(link, target):
    # cmd prints in the console code page; keep bytes and decode leniently for the skip message.
    made = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True)
    if made.returncode != 0:
        pytest.skip(f"cannot create a junction: {(made.stdout + made.stderr).decode(errors='replace')}")


def _lanes_fixture(roots):
    """Several lanes, markets and epochs plus files that must never be copied."""
    archive, state, _ = roots
    _ledger(archive / "paper" / "autotrader.sqlite", ["archive"])
    lanes = state / "autotrader" / "lanes"
    expected = {"autotrader.sqlite", "enabled.json", "policy-history.json", "manifest.json"}
    for lane, market, epoch in (("L0", "KR", 1), ("L0", "US", 1), ("L1", "KR", 1), ("L1", "KR", 2),
                                ("regime", "US", 3)):
        epoch_dir = lanes / lane / market / f"epoch-{epoch}"
        _ledger(epoch_dir / "autotrader.sqlite", [f"{lane}-{market}-{epoch}"])
        (epoch_dir / "policy.json").write_text(json.dumps({"lane": lane, "epoch": epoch}))
        (epoch_dir / f"autotrader-{market.lower()}-status.json").write_text("{}")
        (epoch_dir / f"autotrader-{market.lower()}.lock").write_text("pid")
        (epoch_dir / "rules-cache").mkdir()
        (epoch_dir / "rules-cache" / "kr-2026-12-10.json").write_text("{}")
        rel = f"lanes/{lane}/{market}/epoch-{epoch}"
        expected |= {f"{rel}/autotrader.sqlite", f"{rel}/policy.json"}
    _ledger(lanes / "L1" / "KR" / "market-data.sqlite", ["bars"])
    (lanes / "L1" / "KR" / "lane-run.json").write_text("{}")
    (lanes / "L1" / "KR" / "window.json").write_text('{"window":"kr"}')
    (lanes / "kis-quote-token.json").write_bytes(TOKEN_SECRET)
    (lanes / "kis-quote-token.json.lock").write_text("")
    (lanes / "r6.lock").write_text("")
    for name in ("frozen-l0.json", "window.json", "policy-history.json"):
        (lanes / name).write_text(json.dumps({"name": name}))
    expected |= {"lanes/L1/KR/window.json", "lanes/frozen-l0.json", "lanes/window.json",
                 "lanes/policy-history.json"}
    vts = state / "kis-strategy"
    _ledger(vts / "kr-strategy.sqlite", ["vts-kr"])
    (vts / "kr-strategy.sqlite.paper.lock").write_text("")
    (vts / "strategy.lock").write_text("")
    expected.add("kis-strategy/kr-strategy.sqlite")
    return expected


def _assert_manifest(snapshot, roots):
    manifest_bytes = (snapshot / "manifest.json").read_bytes()
    manifest = json.loads(manifest_bytes)
    entries = {entry["path"]: entry for entry in manifest["files"]}
    assert set(entries) == _files(snapshot) - {"manifest.json"}
    for rel, entry in entries.items():
        data = (snapshot / rel).read_bytes()
        assert entry["size"] == len(data)
        assert entry["sha256"] == hashlib.sha256(data).hexdigest()
        assert entry.get("integrity") == ("ok" if rel.endswith(".sqlite") else None)
    assert manifest["created_at"]
    assert set(manifest["sources"]) == {"archive_root", "state_root"}
    assert Path(manifest["sources"]["state_root"]) == roots[1].resolve()
    assert b"fixture-secret-value" not in manifest_bytes and b"token" not in manifest_bytes.lower()
    return entries


def test_backup_captures_committed_wal_rows_and_preserves_sources_and_daily_copy(roots):
    archive, state, backup = roots
    database = archive / "paper" / "autotrader.sqlite"
    policies = list((state / "autotrader").iterdir())
    with closing(sqlite3.connect(database)) as writer:
        assert writer.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",)
        writer.execute("PRAGMA wal_autocheckpoint=0")
        writer.execute("CREATE TABLE fixture (value TEXT)")
        writer.execute("INSERT INTO fixture VALUES ('committed')")
        writer.commit()
        writer.execute("INSERT INTO fixture VALUES ('uncommitted')")
        original = {path: path.read_bytes() for path in (database, database.with_suffix(".sqlite-wal"), *policies)}

        run = _run(roots)
        assert run.returncode == 0, run.stderr
        snapshot = _daily(backup)
        assert {path.name for path in snapshot.iterdir()} == {
            database.name, "manifest.json", *(path.name for path in policies)}
        assert all(path.read_bytes() == contents for path, contents in original.items())
        for path in policies:
            assert (snapshot / path.name).read_bytes() == original[path]
        with closing(sqlite3.connect(snapshot / database.name)) as saved:
            assert saved.execute("PRAGMA integrity_check").fetchone() == ("ok",)
            assert saved.execute("SELECT value FROM fixture").fetchall() == [("committed",)]

        writer.commit()
        policies[0].write_bytes(b'{}')
        run = _run(roots)
        assert run.returncode == 0, run.stderr
        assert list(backup.iterdir()) == [snapshot]
        assert (snapshot / policies[0].name).read_bytes() == original[policies[0]]


def test_retention_only_prunes_expired_managed_snapshots(roots):
    archive, _, backup = roots
    database = archive / "paper" / "autotrader.sqlite"
    with closing(sqlite3.connect(database)) as writer:
        writer.execute("CREATE TABLE fixture (value TEXT)")
    old, boundary, future = (_daily(backup, age) for age in (30, 29, -1))
    invalid = backup / "ledgers-2000-13-99"
    unrelated = backup / "backup-2000-01-01"
    extra_file = _daily(backup, 31)
    for path in (old, boundary, future, invalid, unrelated, extra_file):
        path.mkdir(parents=True)
        (path / "enabled.json").write_bytes(b'{}')
    (extra_file / "notes.txt").write_text("fixture")

    run = _run(roots)
    assert run.returncode == 0, run.stderr
    assert not old.exists()
    assert all(path.exists() for path in (boundary, future, invalid, unrelated, extra_file))
    with closing(sqlite3.connect(_daily(backup) / database.name)) as saved:
        assert saved.execute("SELECT value FROM fixture").fetchall() == []


def test_policy_history_is_optional_and_added_to_the_daily_copy_once_recorded(roots):
    archive, state, backup = roots
    database = archive / "paper" / "autotrader.sqlite"
    with closing(sqlite3.connect(database)) as writer:
        writer.execute("CREATE TABLE fixture (value TEXT)")
    history = state / "autotrader/policy-history.json"
    history.unlink()

    run = _run(roots)
    assert run.returncode == 0, run.stderr
    snapshot = _daily(backup)
    assert {path.name for path in snapshot.iterdir()} == {database.name, "enabled.json", "manifest.json"}

    history.write_bytes(b'{"changes":[]}')
    run = _run(roots)
    assert run.returncode == 0, run.stderr
    assert (snapshot / history.name).read_bytes() == b'{"changes":[]}'
    assert list(backup.iterdir()) == [snapshot]
    _assert_manifest(snapshot, roots)


@pytest.mark.parametrize("bad_input", ["missing_policy", "missing_database", "empty_database", "invalid_database"])
def test_bad_input_never_publishes_partial_copy_or_prunes_retention(roots, bad_input):
    archive, state, backup = roots
    database = archive / "paper" / "autotrader.sqlite"
    if bad_input == "missing_policy":
        with closing(sqlite3.connect(database)) as writer:
            writer.execute("CREATE TABLE fixture (value TEXT)")
        (state / "autotrader/enabled.json").unlink()
    elif bad_input != "missing_database":
        database.write_bytes(b"" if bad_input == "empty_database" else b"invalid fixture")
    old = _daily(backup, 30)
    old.mkdir(parents=True)
    (old / "enabled.json").write_bytes(b'{}')

    run = _run(roots)
    assert run.returncode != 0
    assert list(backup.iterdir()) == [old]
    assert database.exists() is (bad_input != "missing_database")


def test_lane_and_vts_ledgers_are_mirrored_without_tokens_locks_or_market_data(roots):
    archive, state, backup = roots
    expected = _lanes_fixture(roots)
    sources_before = {"state": _tree(state), "archive": _tree(archive)}

    run = _run(roots)
    assert run.returncode == 0, run.stderr
    snapshot = _daily(backup)
    assert _files(snapshot) == expected
    assert not any("token" in rel or rel.endswith(".lock") or "market-data" in rel for rel in _files(snapshot))
    assert all(TOKEN_SECRET not in data for data in _tree(snapshot).values())
    entries = _assert_manifest(snapshot, roots)
    assert {rel for rel, entry in entries.items() if "integrity" in entry} == {
        rel for rel in expected if rel.endswith(".sqlite")}
    assert _rows(snapshot / "lanes/L1/KR/epoch-2/autotrader.sqlite") == ["L1-KR-2"]
    assert _rows(snapshot / "lanes/regime/US/epoch-3/autotrader.sqlite") == ["regime-US-3"]
    assert _rows(snapshot / "kis-strategy/kr-strategy.sqlite") == ["vts-kr"]
    assert (snapshot / "lanes/L0/KR/epoch-1/policy.json").read_bytes() == (
        state / "autotrader/lanes/L0/KR/epoch-1/policy.json").read_bytes()
    # Nothing was created, removed or changed under the source roots (no lock or journal files).
    assert {"state": _tree(state), "archive": _tree(archive)} == sources_before
    assert [path.name for path in backup.iterdir()] == [snapshot.name]


def test_vts_ledgers_are_optional_and_a_new_one_upgrades_todays_copy(roots):
    archive, state, backup = roots
    _ledger(archive / "paper" / "autotrader.sqlite")
    run = _run(roots)
    assert run.returncode == 0, run.stderr
    snapshot = _daily(backup)
    assert not (snapshot / "kis-strategy").exists() and not (snapshot / "lanes").exists()

    _ledger(state / "kis-strategy" / "us-strategy.sqlite", ["vts-us"])
    run = _run(roots)
    assert run.returncode == 0, run.stderr
    assert _rows(snapshot / "kis-strategy/us-strategy.sqlite") == ["vts-us"]
    assert not (snapshot / "kis-strategy/kr-strategy.sqlite").exists()
    _assert_manifest(snapshot, roots)
    assert [path.name for path in backup.iterdir()] == [snapshot.name]


def test_old_three_file_snapshot_is_upgraded_in_place_and_then_kept(roots):
    archive, state, backup = roots
    expected = _lanes_fixture(roots)
    snapshot = _daily(backup)
    snapshot.mkdir(parents=True)
    _ledger(snapshot / "autotrader.sqlite", ["old copy"])
    (snapshot / "enabled.json").write_bytes(b'{"old":true}')
    (snapshot / "policy-history.json").write_bytes(b'{"old":true}')

    run = _run(roots)
    assert run.returncode == 0, run.stderr
    assert _files(snapshot) == expected
    assert _rows(snapshot / "autotrader.sqlite") == ["archive"]
    assert (snapshot / "enabled.json").read_bytes() == (state / "autotrader/enabled.json").read_bytes()
    _assert_manifest(snapshot, roots)
    assert [path.name for path in backup.iterdir()] == [snapshot.name]  # no staging or retired folders left

    published = _tree(snapshot)
    (state / "autotrader/enabled.json").write_bytes(b'{"enabled":true}')
    run = _run(roots)
    assert run.returncode == 0, run.stderr
    assert _tree(snapshot) == published


@pytest.mark.parametrize("corrupt", ["lane", "vts"])
def test_integrity_failure_fails_without_touching_existing_snapshots(roots, corrupt):
    archive, state, backup = roots
    _lanes_fixture(roots)
    target = (state / "autotrader/lanes/L0/US/epoch-1/autotrader.sqlite" if corrupt == "lane"
              else state / "kis-strategy/kr-strategy.sqlite")
    target.unlink()
    with closing(sqlite3.connect(target)) as writer:
        writer.execute("CREATE TABLE fixture (id INTEGER PRIMARY KEY, value TEXT)")
        writer.execute("CREATE INDEX fixture_value ON fixture(value)")
        writer.executemany("INSERT INTO fixture(value) VALUES (?)", [(f"value-{i:06d}",) for i in range(3000)])
        writer.commit()
        page_size, page_count = writer.execute("PRAGMA page_size").fetchone()[0], writer.execute(
            "PRAGMA page_count").fetchone()[0]
    damaged = bytearray(target.read_bytes())
    offset = page_size * (page_count - 2) + 100
    damaged[offset:offset + 200] = b"\xff" * 200
    target.write_bytes(bytes(damaged))
    today, old = _daily(backup), _daily(backup, 30)
    for snapshot in (today, old):
        snapshot.mkdir(parents=True)
        _ledger(snapshot / "autotrader.sqlite", ["previous"])
        (snapshot / "enabled.json").write_bytes(b'{"previous":true}')
    before = {path.name: _tree(path) for path in backup.iterdir()}

    run = _run(roots)
    assert run.returncode != 0
    assert {path.name: _tree(path) for path in backup.iterdir()} == before


def test_concurrent_wal_writer_is_backed_up_consistently(roots):
    archive, state, backup = roots
    _ledger(archive / "paper" / "autotrader.sqlite")
    lane_db = state / "autotrader/lanes/L0/KR/epoch-1/autotrader.sqlite"
    lane_db.parent.mkdir(parents=True)
    (lane_db.parent / "policy.json").write_text("{}")
    stop, written, errors = threading.Event(), [], []

    def write():
        try:
            with closing(sqlite3.connect(lane_db, timeout=30)) as writer:
                writer.execute("PRAGMA journal_mode=WAL")
                writer.execute("CREATE TABLE IF NOT EXISTS fixture (id INTEGER PRIMARY KEY, value TEXT)")
                writer.commit()
                while not stop.is_set():
                    writer.execute("INSERT INTO fixture (value) VALUES (?)", (f"row-{len(written)}",))
                    writer.commit()
                    written.append(len(written))
                    time.sleep(0.001)
        except Exception as error:  # surfaced in the main thread
            errors.append(error)

    thread = threading.Thread(target=write)
    thread.start()
    try:
        while len(written) < 50:
            time.sleep(0.01)
        run = _run(roots)
    finally:
        stop.set()
        thread.join()
    assert not errors
    assert run.returncode == 0, run.stderr
    assert len(written) > 50
    copy = _daily(backup) / "lanes/L0/KR/epoch-1/autotrader.sqlite"
    with closing(sqlite3.connect(copy)) as saved:
        assert saved.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        ids = [row for (row,) in saved.execute("SELECT id FROM fixture ORDER BY id")]
    assert 50 <= len(ids) <= len(written)
    assert ids == list(range(1, len(ids) + 1))  # a committed prefix, no torn transactions
    _assert_manifest(_daily(backup), roots)


@pytest.mark.parametrize("where", ["lane_dir", "lanes_root", "vts_dir"])
def test_source_junctions_are_refused(roots, tmp_path, where):
    archive, state, backup = roots
    _ledger(archive / "paper" / "autotrader.sqlite")
    outside = tmp_path / "outside"
    _ledger(outside / "autotrader.sqlite", ["outside"])
    (outside / "policy.json").write_text("{}")
    (outside / "kr-strategy.sqlite").write_bytes((outside / "autotrader.sqlite").read_bytes())
    if where == "lane_dir":
        (state / "autotrader/lanes/L0/KR").mkdir(parents=True)
        _junction(state / "autotrader/lanes/L0/KR/epoch-1", outside)
    elif where == "lanes_root":
        _junction(state / "autotrader/lanes", outside)
    else:
        _junction(state / "kis-strategy", outside)
    outside_before = _tree(outside)
    today = _daily(backup)
    today.mkdir(parents=True)
    (today / "enabled.json").write_bytes(b"{}")

    run = _run(roots)
    assert run.returncode != 0
    assert "junction" in run.stderr
    assert _files(today) == {"enabled.json"}
    assert [path.name for path in backup.iterdir()] == [today.name]
    assert _tree(outside) == outside_before


def test_backup_junctions_are_never_followed_by_publishing_or_pruning(roots, tmp_path):
    archive, _, backup = roots
    _ledger(archive / "paper" / "autotrader.sqlite")
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "enabled.json").write_bytes(b"{}")
    backup.mkdir()
    _junction(_daily(backup, 40), outside)
    nested_old = _daily(backup, 35)
    (nested_old / "lanes/L0/KR/epoch-1").mkdir(parents=True)
    _junction(nested_old / "lanes/L0/US", outside)

    run = _run(roots)
    assert run.returncode == 0, run.stderr
    assert _daily(backup, 40).exists() and nested_old.exists()
    assert _tree(outside) == {"enabled.json": b"{}"}

    shutil.rmtree(_daily(backup))
    _junction(_daily(backup), outside)
    run = _run(roots)
    assert run.returncode != 0
    assert _tree(outside) == {"enabled.json": b"{}"}


def test_pruning_removes_only_owned_nested_snapshots_and_tolerates_concurrent_runs(roots):
    archive, state, backup = roots
    _lanes_fixture(roots)
    assert _run(roots).returncode == 0
    template = _daily(backup)
    expired = [_daily(backup, age) for age in range(30, 45)]
    for path in expired:
        shutil.copytree(template, path)
    kept_boundary = _daily(backup, 29)
    shutil.copytree(template, kept_boundary)
    foreign = _daily(backup, 50)
    shutil.copytree(template, foreign)
    (foreign / "lanes/L0/KR/epoch-1/notes.txt").write_text("not a backup file")
    token_copy = _daily(backup, 51)
    shutil.copytree(template, token_copy)
    (token_copy / "lanes/kis-quote-token.json").write_bytes(b"{}")

    runs = [subprocess.Popen(_command(roots), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            for _ in range(2)]
    results = [run.communicate(timeout=60) + (run.returncode,) for run in runs]
    assert all(code == 0 for *_, code in results), results
    assert not any(path.exists() for path in expired)
    assert kept_boundary.exists() and template.exists()
    assert (foreign / "lanes/L0/KR/epoch-1/notes.txt").exists()
    assert (token_copy / "lanes/kis-quote-token.json").exists()
    assert sorted(path.name for path in backup.iterdir()) == sorted(
        path.name for path in (template, kept_boundary, foreign, token_copy))
