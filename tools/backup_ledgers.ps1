[CmdletBinding()]
param(
    [Parameter(Mandatory)][string] $ArchiveRoot,
    [Parameter(Mandatory)][string] $StateRoot,
    [Parameter(Mandatory)][string] $BackupRoot,
    [string] $PythonPath = 'python.exe'
)

$ErrorActionPreference = 'Stop'

# Connection.backup uses the same SQLite online backup API as .backup.
# Ship the worker inline so this script can run from any working directory.
@'
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path
import re
import shutil
import sqlite3
import stat
import sys
import tempfile

archive, state, root = (Path(arg).resolve() for arg in sys.argv[1:])
sources = (archive / 'paper' / 'autotrader.sqlite',
           state / 'autotrader' / 'enabled.json',
           state / 'autotrader' / 'policy-history.json')
names = {source.name for source in sources}
# policy-history.json exists only after the owner first records a policy hash.
optional = {'policy-history.json'}


def plain(stat_result):
    return (not stat.S_ISLNK(stat_result.st_mode)
            and not getattr(stat_result, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def snapshot_files(path):
    """Find only files owned by this backup, without following links or junctions."""
    info = path.lstat()
    if not plain(info) or not stat.S_ISDIR(info.st_mode):
        return None
    files = list(path.iterdir())
    for file in files:
        info = file.lstat()
        if file.name not in names or not plain(info) or not stat.S_ISREG(info.st_mode):
            return None
    return files


def complete(path):
    try:
        files = snapshot_files(path)
    except FileNotFoundError:
        return False
    if files is None:
        return False
    required = names - {name for name in optional if not (state / 'autotrader' / name).is_file()}
    return required <= {file.name for file in files}


today = date.today()
snapshot = root / f'ledgers-{today.isoformat()}'
root.mkdir(parents=True, exist_ok=True)
if not complete(snapshot):
    with tempfile.TemporaryDirectory(prefix='.ledgers-', dir=root) as staging:
        stage = Path(staging)
        present = [source for source in sources if source.name not in optional or source.is_file()]
        for source in present:
            if not source.is_file():
                raise FileNotFoundError(f'Missing backup input: {source.name}')
        database, *policies = present
        if not database.stat().st_size:
            raise ValueError('Backup input autotrader.sqlite is empty')
        with closing(sqlite3.connect(database.resolve().as_uri() + '?mode=ro', uri=True)) as src:
            with closing(sqlite3.connect(stage / database.name)) as dst:
                src.backup(dst)
        for policy in policies:
            shutil.copyfile(policy, stage / policy.name)
        try:
            stage.rename(snapshot)
        except OSError:
            if complete(snapshot):
                pass
            elif snapshot_files(snapshot) is not None and (stage / 'policy-history.json').is_file():
                # The history appeared after today's copy: add it and keep the rest of the first copy.
                (stage / 'policy-history.json').replace(snapshot / 'policy-history.json')
                if not complete(snapshot):
                    raise
            else:
                raise

# Count today plus the preceding 29 local calendar dates. Prune only after
# a complete snapshot exists. Interrupted pruning can finish on the next run.
for old in root.iterdir():
    if not re.fullmatch(r'ledgers-\d{4}-\d{2}-\d{2}', old.name):
        continue
    try:
        backup_date = date.fromisoformat(old.name.removeprefix('ledgers-'))
    except ValueError:
        continue
    if backup_date >= today - timedelta(days=29):
        continue
    try:
        files = snapshot_files(old)
        if files is not None:
            for file in files:
                file.unlink(missing_ok=True)
            old.rmdir()
    except FileNotFoundError:
        pass  # another run already pruned this directory

print(f'Ledger backup available: {snapshot.name}')
'@ | & $PythonPath -I - $ArchiveRoot $StateRoot $BackupRoot
exit $LASTEXITCODE
