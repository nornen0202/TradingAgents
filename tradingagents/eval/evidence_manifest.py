"""Evidence inventory and comparison for offline research inputs."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import hashlib
import math
import os
import shlex
from pathlib import Path
import sys
from typing import Any, Iterable
from urllib.parse import parse_qs, unquote, urlsplit


ABS_TOL = 1e-12
REL_TOL = 1e-12


@dataclass(frozen=True)
class InputReceipt:
    path: str
    size: int | None
    sha256: str | None
    status: str
    reason: str | None = None


def input_receipt(path: Path) -> InputReceipt:
    try:
        before = path.stat()
        with path.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        after = path.stat()
    except PermissionError:
        return InputReceipt(str(path), None, None, "NOT_AVAILABLE", "ACCESS_DENIED")
    except FileNotFoundError:
        return InputReceipt(str(path), None, None, "NOT_AVAILABLE", "INPUT_MISSING")
    except OSError:
        return InputReceipt(str(path), None, None, "UNKNOWN", "INPUT_UNREADABLE")
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        return InputReceipt(str(path), None, None, "UNKNOWN", "INPUT_CHANGED_DURING_READ")
    return InputReceipt(str(path), after.st_size, digest, "HASHED")


def verify_inputs(receipts: Iterable[InputReceipt]) -> list[InputReceipt]:
    """Return any receipt that could not be verified unchanged."""
    return [receipt for receipt in receipts
            if receipt.status != "HASHED" or input_receipt(Path(receipt.path)) != receipt]


def compare(expected: Any, actual: Any, source_hash: str | None, *, reason: str | None = None) -> dict:
    if expected is None and actual is None and source_hash is None:
        reason = reason or "EVIDENCE_ABSENT"
    numeric = type(expected) in (int, float) and type(actual) in (int, float)
    if numeric and (type(expected) is float or type(actual) is float):
        same = math.isclose(expected, actual, rel_tol=REL_TOL, abs_tol=ABS_TOL)
    else:
        same = type(expected) is type(actual) and expected == actual
    return {
        "expected": expected, "actual": actual,
        "difference": actual - expected if numeric else None,
        "status": "NOT_AVAILABLE" if reason else ("MATCH" if same else "DIFFERENCE"),
        "reason": reason or (None if same else "REPRODUCTION_DIFFERENCE"),
        "source_hash": source_hash,
    }


def available_before(entry: datetime, **observations: datetime | None) -> dict:
    """Check original judgment and candidate availability independently of run_id."""
    if entry.utcoffset() is None:
        raise ValueError("entry must include an offset")
    timestamps = {}
    for field, stamp in observations.items():
        if stamp is not None and stamp.utcoffset() is not None:
            timestamps[field] = stamp.astimezone(timezone.utc)
        else:
            timestamps[field] = None
    late = [field for field, stamp in timestamps.items() if stamp is not None and stamp >= entry]
    missing = [field for field, stamp in timestamps.items() if stamp is None]
    return {"status": "FAIL" if late else ("UNKNOWN" if missing or not timestamps else "PASS"),
            "entry_at": entry.astimezone(timezone.utc).isoformat(), "late": late, "missing": missing,
            "observations": {key: value.isoformat() if value else None for key, value in timestamps.items()}}


def inventory(paths: Iterable[Path]) -> list[dict]:
    return [asdict(input_receipt(path)) for path in dict.fromkeys(paths)]



@dataclass
class OfflineAudit:
    blocked: list[str] = field(default_factory=list)
    permitted_writes: int = 0


def _descriptor_path(fd: int) -> Path:
    if os.name != "nt":
        return Path(os.readlink(f"/proc/self/fd/{fd}"))
    import ctypes
    from ctypes import wintypes
    import msvcrt

    final_path = ctypes.WinDLL("kernel32", use_last_error=True).GetFinalPathNameByHandleW
    final_path.argtypes = (wintypes.HANDLE, wintypes.LPWSTR, wintypes.DWORD, wintypes.DWORD)
    final_path.restype = wintypes.DWORD
    buffer = ctypes.create_unicode_buffer(32768)
    handle = msvcrt.get_osfhandle(fd)
    length = final_path(handle, buffer, len(buffer), 0)
    if not 0 < length < len(buffer):
        raise OSError("cannot verify write descriptor")
    return Path(buffer.value)


def _canonical_path(path: Path) -> Path:
    resolved = path.resolve()
    if os.name != "nt":
        return resolved
    native = str(resolved)
    prefix = chr(92) * 2 + "?" + chr(92)
    if native.upper().startswith(prefix + "UNC" + chr(92)):
        return Path(chr(92) * 2 + native[len(prefix) + 4:])
    return Path(native.removeprefix(prefix))


@contextmanager
def offline_guard(*output_roots: Path, readonly: Iterable[Path] = ()):
    """Fail local research on socket use, unexpected processes, or an out-of-scope write.

    Audit hooks remain registered until process exit; the closure becomes inactive
    when this context ends. Invoke on a dedicated offline run or test process.
    """
    allowed = tuple(_canonical_path(path) for path in output_roots)
    protected = tuple(_canonical_path(path) for path in readonly)
    results = OfflineAudit()
    active = True
    write_flags = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND

    def deny(event):
        results.blocked.append(event)
        raise PermissionError(f"offline evidence boundary rejected {event}")

    def check_path(value, event):
        try:
            path = _canonical_path(_descriptor_path(value) if type(value) is int else Path(os.fsdecode(value)))
        except (OSError, TypeError, ValueError):
            deny(event)
        if not any(path.is_relative_to(root) for root in allowed) or any(path.is_relative_to(root) for root in protected):
            deny(event)
        results.permitted_writes += 1

    def audit(event, args):
        if not active:
            return
        if event.startswith("socket.") or event in {"os.system", "os.startfile", "os.exec", "os.posix_spawn"}:
            deny(event)
        if event == "subprocess.Popen":
            _, command, _, _ = args
            if isinstance(command, str):
                command = shlex.split(command, posix=False)
            safe_git = (isinstance(command, (tuple, list)) and len(command) >= 2
                        and Path(command[0]).name.lower() in {"git", "git.exe"}
                        and command[1] in {"rev-parse", "status", "diff"}
                        and not any(arg.startswith("--output") for arg in command[2:]))
            if not safe_git:
                deny(event)
        if event == "open":
            file, _, flags = args
            if flags & write_flags:
                check_path(file, event)
        elif event == "sqlite3.connect":
            target = os.fsdecode(args[0])
            if target == ":memory:":
                return
            if target.startswith("file:"):
                url = urlsplit(target)
                options = parse_qs(url.query)
                if options == {"mode": ["ro"], "immutable": ["1"]}:
                    return
                target = unquote(url.path)
                if os.name == "nt" and len(target) > 2 and target[0] == "/" and target[2] == ":":
                    target = target[1:]
            check_path(target, event)
        elif event in {"os.mkdir", "os.remove", "os.rmdir", "os.chmod", "os.chown", "os.utime", "os.truncate"}:
            check_path(args[0], event)
        elif event == "os.rename":
            check_path(args[0], event)
            check_path(args[1], event)
        elif event in {"os.link", "os.symlink", "os.chdir", "os.chdir_fd"}:
            deny(event)

    sys.addaudithook(audit)
    try:
        yield results
    finally:
        active = False
