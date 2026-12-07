from contextlib import closing
from datetime import date, timedelta
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys

import pytest


SCRIPT = Path(__file__).parents[1] / "tools/backup_ledgers.ps1"
pytestmark = pytest.mark.skipif(not shutil.which("powershell.exe"), reason="Windows PowerShell required")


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


def _run(roots):
    archive, state, backup = roots
    return subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-File", str(SCRIPT),
         "-ArchiveRoot", str(archive), "-StateRoot", str(state), "-BackupRoot", str(backup),
         "-PythonPath", sys.executable],
        capture_output=True, text=True, timeout=30,
    )


def _daily(root, days_ago=0):
    return root / f"ledgers-{date.today() - timedelta(days=days_ago)}"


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
        assert {path.name for path in snapshot.iterdir()} == {database.name, *(path.name for path in policies)}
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
    assert {path.name for path in snapshot.iterdir()} == {database.name, "enabled.json"}

    history.write_bytes(b'{"changes":[]}')
    run = _run(roots)
    assert run.returncode == 0, run.stderr
    assert (snapshot / history.name).read_bytes() == b'{"changes":[]}'
    assert list(backup.iterdir()) == [snapshot]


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
