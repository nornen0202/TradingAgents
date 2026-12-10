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
# Keep the worker ASCII-only: Windows PowerShell pipes it with $OutputEncoding.
@'
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import sqlite3
import stat
import sys
import tempfile

archive, state, root = (Path(arg).resolve() for arg in sys.argv[1:])
ROOT_FILES = ('autotrader.sqlite', 'enabled.json', 'policy-history.json')
VTS_FILES = ('kr-strategy.sqlite', 'us-strategy.sqlite')
LANE_ROOT_FILES = ('frozen-l0.json', 'window.json', 'policy-history.json')
MANIFEST = 'manifest.json'
EPOCH = re.compile(r'epoch-\d+')
BUSY_TIMEOUT_SECONDS = 30


def plain(stat_result):
    return (not stat.S_ISLNK(stat_result.st_mode)
            and not getattr(stat_result, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def lane_kind(parts):
    """Classify a path relative to lanes/: 'sqlite', 'copy' or None (not backed up)."""
    name = parts[-1]
    lowered = name.lower()
    # Broker tokens, lock files and the shared market-data cache are never copied.
    if 'token' in lowered or lowered.endswith('.lock') or lowered == 'market-data.sqlite':
        return None
    if len(parts) == 4 and EPOCH.fullmatch(parts[2]) and name in ('autotrader.sqlite', 'policy.json'):
        return 'sqlite' if name == 'autotrader.sqlite' else 'copy'
    if len(parts) == 1 and name in LANE_ROOT_FILES:
        return 'copy'
    if name == 'window.json':
        return 'copy'
    return None


def owned_file(parts):
    if len(parts) == 1:
        return parts[0] in ROOT_FILES or parts[0] == MANIFEST
    if parts[0] == 'kis-strategy':
        return len(parts) == 2 and parts[1] in VTS_FILES
    if parts[0] == 'lanes':
        return lane_kind(parts[1:]) is not None
    return False


def owned_dir(parts):
    return parts == ('kis-strategy',) or parts[0] == 'lanes'


def snapshot_tree(path):
    """Map an owned snapshot without following links or junctions.

    Returns (files, dirs): files maps a relative posix path to (path, lstat) and
    dirs lists subdirectories deepest first. Returns None when anything in the
    snapshot does not belong to a backup. Raises OSError (FileNotFoundError when
    pruned concurrently) if the snapshot or part of it disappears.
    """
    info = path.lstat()
    if not plain(info) or not stat.S_ISDIR(info.st_mode):
        return None
    files, dirs, pending = {}, [], [(path, ())]
    while pending:
        directory, rel = pending.pop()
        with os.scandir(directory) as entries:
            children = list(entries)
        for entry in children:
            child = Path(entry.path)
            info = child.lstat()
            parts = rel + (entry.name,)
            if not plain(info):
                return None
            if stat.S_ISDIR(info.st_mode) and owned_dir(parts):
                dirs.append((len(parts), child))
                pending.append((child, parts))
            elif stat.S_ISREG(info.st_mode) and owned_file(parts):
                files['/'.join(parts)] = (child, info)
            else:
                return None
    dirs.sort(key=lambda item: item[0], reverse=True)
    return files, [directory for _, directory in dirs]


def complete(path, required):
    """Complete: the manifest lists exactly the snapshot's files and covers every required source."""
    try:
        tree = snapshot_tree(path)
        if tree is None:
            return False
        files, _ = tree
        if MANIFEST not in files:
            return False
        manifest = json.loads(files[MANIFEST][0].read_bytes())
        entries = {entry['path']: entry for entry in manifest['files']}
    except (OSError, ValueError, KeyError, TypeError):
        return False
    if set(entries) != set(files) - {MANIFEST} or not required <= set(entries):
        return False
    for rel, entry in entries.items():
        if files[rel][1].st_size != entry.get('size'):
            return False
        if rel.endswith('.sqlite') and entry.get('integrity') != 'ok':
            return False
    return True


def remove_owned(path):
    """Delete a snapshot only when every entry belongs to a backup. Tolerates concurrent pruning."""
    try:
        tree = snapshot_tree(path)
    except FileNotFoundError:
        return True
    if tree is None:
        return False
    files, dirs = tree
    for file, _ in files.values():
        file.unlink(missing_ok=True)
    for directory in (*dirs, path):
        try:
            directory.rmdir()
        except FileNotFoundError:
            pass
        except OSError:
            return False  # something new appeared; leave it for inspection
    return True


def refuse_link(path, rel):
    if not plain(path.lstat()):
        raise ValueError(f'Refusing link or junction in backup source: {rel}')


def walk_lanes(base, rel=()):
    """Yield (relative parts, path) for regular files without following links or junctions."""
    try:
        with os.scandir(base) as entries:
            children = sorted(entries, key=lambda entry: entry.name)
    except FileNotFoundError:
        return
    for entry in children:
        child = Path(entry.path)
        parts = rel + (entry.name,)
        try:
            info = child.lstat()
        except FileNotFoundError:
            continue
        if not plain(info):
            raise ValueError('Refusing link or junction in backup source: lanes/' + '/'.join(parts))
        if stat.S_ISDIR(info.st_mode):
            yield from walk_lanes(child, parts)
        elif stat.S_ISREG(info.st_mode):
            yield parts, child


def discover():
    """Return {relative snapshot path: (source path, 'sqlite' or 'copy')} for the current sources."""
    autotrader = state / 'autotrader'
    sources = {'autotrader.sqlite': (archive / 'paper' / 'autotrader.sqlite', 'sqlite'),
               'enabled.json': (autotrader / 'enabled.json', 'copy')}
    # policy-history.json exists only after the owner first records a policy hash.
    if (autotrader / 'policy-history.json').is_file():
        sources['policy-history.json'] = (autotrader / 'policy-history.json', 'copy')
    if os.path.lexists(state / 'kis-strategy'):
        refuse_link(state / 'kis-strategy', 'kis-strategy')
    for name in VTS_FILES:
        source = state / 'kis-strategy' / name
        if os.path.lexists(source):
            refuse_link(source, f'kis-strategy/{name}')
            if source.is_file():
                sources[f'kis-strategy/{name}'] = (source, 'sqlite')
    lanes = autotrader / 'lanes'
    if os.path.lexists(lanes):
        refuse_link(lanes, 'lanes')
        for parts, source in walk_lanes(lanes):
            kind = lane_kind(parts)
            if kind:
                sources['lanes/' + '/'.join(parts)] = (source, kind)
    return sources


def copy_sqlite(source, target):
    # Read-only URI source with a busy timeout: no lock files and no writes to the source.
    uri = source.absolute().as_uri() + '?mode=ro'
    with closing(sqlite3.connect(uri, uri=True, timeout=BUSY_TIMEOUT_SECONDS)) as src:
        with closing(sqlite3.connect(target)) as dst:
            src.backup(dst)


def integrity(path):
    with closing(sqlite3.connect(path)) as connection:
        rows = connection.execute('PRAGMA integrity_check').fetchall()
    return 'ok' if rows == [('ok',)] else '; '.join(str(row[0]) for row in rows)[:500]


def sha256(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def build(stage, sources):
    for rel in ('autotrader.sqlite', 'enabled.json'):
        if not sources[rel][0].is_file():
            raise FileNotFoundError(f'Missing backup input: {rel}')
    if not sources['autotrader.sqlite'][0].stat().st_size:
        raise ValueError('Backup input autotrader.sqlite is empty')
    for rel, (source, kind) in sorted(sources.items()):
        target = stage.joinpath(*rel.split('/'))
        target.parent.mkdir(parents=True, exist_ok=True)
        if kind == 'sqlite':
            copy_sqlite(source, target)
        else:
            shutil.copyfile(source, target)
    entries = []
    for rel, (_, kind) in sorted(sources.items()):
        target = stage.joinpath(*rel.split('/'))
        entry = {'path': rel}
        if kind == 'sqlite':
            entry['integrity'] = integrity(target)
            if entry['integrity'] != 'ok':
                raise ValueError(f'Integrity check failed for {rel}: {entry["integrity"]}')
        entry['size'] = target.stat().st_size
        entry['sha256'] = sha256(target)
        entries.append(entry)
    manifest = {'format': 1,
                'created_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                'sources': {'archive_root': str(archive), 'state_root': str(state)},
                'files': entries}
    (stage / MANIFEST).write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n', encoding='ascii')


def publish(stage, snapshot, required):
    try:
        stage.rename(snapshot)
        return
    except OSError:
        if not os.path.lexists(snapshot):
            raise
    if complete(snapshot, required):
        return  # a concurrent run already published a complete copy
    # Replace an incomplete copy: move it aside, publish, then delete it; restore on failure.
    retired = Path(tempfile.mkdtemp(prefix='.ledgers-retired-', dir=root))
    held = retired / snapshot.name
    try:
        snapshot.rename(held)
    except FileNotFoundError:
        held = None
    try:
        stage.rename(snapshot)
    except OSError:
        if held is not None and not os.path.lexists(snapshot):
            held.rename(snapshot)  # if this fails the previous copy stays in the retired folder
            held = None
        if not complete(snapshot, required):
            raise
    if held is not None and not remove_owned(held):
        raise RuntimeError(f'Previous copy kept for inspection: {retired.name}')
    try:
        retired.rmdir()
    except OSError:
        pass


today = date.today()
snapshot = root / f'ledgers-{today.isoformat()}'
root.mkdir(parents=True, exist_ok=True)
sources = discover()
required = set(sources)
if not complete(snapshot, required):
    if os.path.lexists(snapshot):
        try:
            owned = snapshot_tree(snapshot) is not None
        except FileNotFoundError:
            owned = True
        if not owned:
            raise RuntimeError(f'Refusing to replace unmanaged content in {snapshot.name}')
    with tempfile.TemporaryDirectory(prefix='.ledgers-', dir=root) as staging:
        stage = Path(staging)
        build(stage, sources)
        publish(stage, snapshot, required)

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
        remove_owned(old)
    except OSError as error:  # e.g. another run is deleting the same folder
        # stdout, not stderr: Windows PowerShell can turn native stderr into a terminating error.
        print(f'Skipped pruning {old.name}: {error.__class__.__name__}')

print(f'Ledger backup available: {snapshot.name}')
'@ | & $PythonPath -I - $ArchiveRoot $StateRoot $BackupRoot
exit $LASTEXITCODE
