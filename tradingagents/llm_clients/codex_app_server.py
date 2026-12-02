from __future__ import annotations

import json
import errno
import os
import queue
import re
import shutil
import subprocess
import threading
import time
import tempfile
import uuid
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from .codex_binary import codex_binary_error_message, resolve_codex_binary



# The app-server needs to find its own binary, home and network, not the parent's brokerage, notification or
# repository credentials. Pass an allowlist; TRADINGAGENTS_CODEX_EXTRA_ENV (comma-separated names) adds more.
_CODEX_ENV_NAMES = frozenset({
    "PATH", "PATHEXT", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "USERPROFILE", "HOME", "HOMEDRIVE",
    "HOMEPATH", "USERNAME", "USER", "LOGNAME", "APPDATA", "LOCALAPPDATA", "PROGRAMDATA", "PROGRAMFILES",
    "PROGRAMFILES(X86)", "PROGRAMW6432", "COMMONPROGRAMFILES", "COMMONPROGRAMFILES(X86)", "COMMONPROGRAMW6432",
    "TEMP", "TMP", "TMPDIR", "LANG", "LANGUAGE", "TZ", "TERM", "SHELL", "OS", "PROCESSOR_ARCHITECTURE",
    "NUMBER_OF_PROCESSORS", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "ALL_PROXY", "SSL_CERT_FILE", "SSL_CERT_DIR",
    "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE", "NODE_EXTRA_CA_BUNDLE",
})
_CODEX_ENV_PREFIXES = ("CODEX_", "OPENAI_", "LC_", "XDG_")


def _codex_subprocess_env(environ: Mapping[str, str]) -> dict[str, str]:
    extra = {name.strip().upper() for name in str(environ.get("TRADINGAGENTS_CODEX_EXTRA_ENV", "")).split(",")
             if name.strip()}
    allowed = _CODEX_ENV_NAMES | extra
    return {key: value for key, value in environ.items()
            if key.upper() in allowed or key.upper().startswith(_CODEX_ENV_PREFIXES)}


class CodexAppServerError(RuntimeError):
    """Raised when the Codex app-server request cycle fails."""


class CodexAppServerTimeoutError(CodexAppServerError):
    """Raised when a bounded app-server operation exceeds its deadline."""


class CodexAppServerAuthError(CodexAppServerError):
    """Raised when Codex login is missing or unusable."""


class CodexAppServerStorageError(CodexAppServerError):
    """Local storage failed before authentication could be checked."""


class CodexAppServerBinaryError(CodexAppServerError):
    """Raised when the Codex binary cannot be started."""


class CodexModelUnavailableError(CodexAppServerError):
    """Raised when the requested Codex model is absent from model/list."""


class CodexStructuredOutputError(CodexAppServerError):
    """Raised when Codex does not honor the requested structured output."""


_CODEX_HOME_SEED_FILES = (
    "auth.json",
    "config.toml",
    "models_cache.json",
    ".codex-global-state.json",
    "installation_id",
)
_FALSE_VALUES = {"0", "false", "no", "off"}
_NATIVE_TOOL_BLOCK_PATTERNS = (
    "rejected: blocked by policy",
    "blocked by policy",
)

_TRADINGAGENTS_CODEX_DEVELOPER_INSTRUCTIONS = """
You are being used as a structured LLM provider inside TradingAgents.
Do not call Codex built-in tools, including shell/terminal commands, filesystem tools, browser/web tools, plugins, MCP tools, or apply_patch.
The only permitted host-tool interface is the JSON tool_calls format described in the user prompt; the host application will execute those tool calls outside this Codex thread.
If a value such as the current date, ticker, market data, or source evidence is not present in the transcript or host tool output, say it is unavailable instead of inspecting the local environment.
Return the requested final JSON directly and do not add markdown fences or progress narration.
""".strip()


@dataclass(slots=True)
class CodexInvocationResult:
    final_text: str
    notifications: list[dict[str, Any]]


class CodexAppServerSession:
    """Minimal JSON-RPC client for `codex app-server` over stdio JSONL."""

    def __init__(
        self,
        *,
        codex_binary: str | None,
        request_timeout: float,
        workspace_dir: str,
        cleanup_threads: bool,
        client_name: str = "tradingagents_codex",
        client_title: str = "TradingAgents Codex Provider",
        client_version: str = "0.2.3",
    ) -> None:
        self.codex_binary = codex_binary
        self.request_timeout = float(request_timeout or 0)
        if (not isinstance(workspace_dir, str) or not workspace_dir.strip()
                or any(ord(char) < 32 or ord(char) == 127 for char in workspace_dir)):
            raise CodexAppServerStorageError("Codex workspace path is invalid.")
        self._workspace_path = Path(workspace_dir).expanduser().absolute()
        if ".." in self._workspace_path.parts:
            raise CodexAppServerStorageError("Codex workspace path is invalid.")
        self.workspace_dir = str(self._workspace_path.resolve())
        self.cleanup_threads = cleanup_threads
        self.client_name = client_name
        self.client_title = client_title
        self.client_version = client_version
        self._proc: subprocess.Popen[str] | None = None
        self._stdout_queue: queue.Queue[dict[str, Any] | None] = queue.Queue()
        self._pending: deque[dict[str, Any]] = deque()
        self._stderr_lines: deque[str] = deque(maxlen=200)
        self._lock = threading.RLock()
        self._request_lock = threading.RLock()
        self._reader_thread: threading.Thread | None = None
        self._stderr_thread: threading.Thread | None = None
        self._codex_home: Path | None = None
        self._sqlite_home: Path | None = None
        self._sqlite_owner: tuple[Path, int, int] | None = None

    def start(self) -> None:
        with self._lock:
            if self._proc is not None:
                return

            self._ordinary_directory(self._workspace_path, create=True)
            if self._workspace_path.resolve() != Path(self.workspace_dir):
                raise CodexAppServerStorageError("Codex workspace boundary changed.")

            binary = resolve_codex_binary(self.codex_binary)
            if not binary:
                raise CodexAppServerBinaryError(codex_binary_error_message(self.codex_binary))
            self.codex_binary = binary
            codex_home = Path(self.workspace_dir) / ".codex-home"
            self._ordinary_directory(codex_home, create=True)
            self._codex_home = codex_home
            sqlite_home = codex_home / ("sqlite-session-" + uuid.uuid4().hex)
            # UUID + exclusive mkdir gives this start ownership of a new scope.
            # Never copy, migrate or reuse a worker's existing SQLite databases.
            sqlite_home.mkdir(exist_ok=False)
            self._ordinary_directory(sqlite_home)
            info = sqlite_home.stat()
            self._sqlite_home = sqlite_home
            self._sqlite_owner = (sqlite_home, info.st_dev, info.st_ino)
            self._seed_codex_home(codex_home)
            self._owned_sqlite_home()
            proc_env = _codex_subprocess_env(os.environ)
            proc_env["CODEX_HOME"] = str(codex_home)
            proc_env["CODEX_SQLITE_HOME"] = str(sqlite_home)

            try:
                self._proc = subprocess.Popen(
                    [binary, "app-server", "--listen", "stdio://", "-c",
                     "sqlite_home=" + json.dumps(str(sqlite_home), ensure_ascii=False)],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    encoding="utf-8",
                    cwd=self.workspace_dir,
                    env=proc_env,
                    bufsize=1,
                )
            except OSError as exc:
                raise CodexAppServerBinaryError(
                    f"Failed to start Codex app-server with binary '{binary}': {exc}"
                ) from exc

            self._start_reader_threads()
            self._initialize()

    @staticmethod
    def _ordinary_directory(path: Path, *, create: bool = False) -> None:
        """Reject literal aliases before resolving or creating a private scope."""
        def check():
            for item in (path, *path.parents):
                try:
                    info = item.lstat()
                except FileNotFoundError:
                    continue
                if item.is_symlink() or getattr(info, "st_file_attributes", 0) & 0x400:
                    raise CodexAppServerStorageError("Codex SQLite path aliases are refused.")
            if path.exists() and not path.is_dir():
                raise CodexAppServerStorageError("Codex SQLite directory is invalid.")
        check()
        if create:
            path.mkdir(parents=True, exist_ok=True)
            check()
        if not path.is_dir():
            raise CodexAppServerStorageError("Codex SQLite directory is unavailable.")

    def _owned_sqlite_home(self) -> Path:
        owner = self._sqlite_owner
        home = self._sqlite_home
        if (owner is None or home is None or home != owner[0] or self._codex_home is None
                or home.parent != self._codex_home
                or re.fullmatch(r"sqlite-session-[a-f0-9]{32}", home.name) is None):
            raise CodexAppServerStorageError("Codex SQLite scope ownership is unavailable.")
        self._ordinary_directory(home)
        info = home.stat()
        if (home.resolve() != self._codex_home.resolve() / home.name
                or (info.st_dev, info.st_ino) != owner[1:]):
            raise CodexAppServerStorageError("Codex SQLite scope ownership changed.")
        return home

    def _seed_codex_home(self, codex_home: Path) -> None:
        source_home = self._source_codex_home()
        if source_home is None:
            return

        try:
            if source_home.resolve() == codex_home.resolve():
                return
        except OSError:
            return

        if not source_home.is_dir():
            return

        for filename in _CODEX_HOME_SEED_FILES:
            source = source_home / filename
            if not source.is_file():
                continue
            destination = codex_home / filename
            temporary = None
            try:
                fd, name = tempfile.mkstemp(prefix=f".{filename}.", suffix=".tmp", dir=codex_home)
                os.close(fd)
                temporary = Path(name)
                shutil.copyfile(source, temporary)
                os.replace(temporary, destination)
            except OSError as exc:
                if exc.errno == errno.ENOSPC or getattr(exc, "winerror", None) in {39, 112}:
                    raise CodexAppServerStorageError(
                        "Codex isolated workspace could not be written: local storage is full."
                    ) from exc
                if filename == "auth.json":
                    raise CodexAppServerAuthError(
                        f"Failed to seed Codex auth from '{source}' to isolated CODEX_HOME "
                        f"'{codex_home}': {exc}"
                    ) from exc
            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)

    @staticmethod
    def _source_codex_home() -> Path | None:
        source_home_value = os.environ.get("CODEX_HOME")
        if source_home_value:
            return Path(source_home_value).expanduser()
        try:
            default_home = Path.home() / ".codex"
        except RuntimeError:
            return None
        return default_home if default_home.is_dir() else None

    def close(self) -> None:
        with self._lock:
            proc = self._proc
            self._proc = None
            if proc is None:
                return

            try:
                if proc.stdin:
                    proc.stdin.close()
            except OSError:
                pass

            try:
                proc.terminate()
                proc.wait(timeout=2)
            except Exception:
                try:
                    proc.kill()
                    proc.wait(timeout=2)
                except Exception:
                    pass
            finally:
                # A failed termination must never remove a live process's WAL.
                try:
                    stopped = type(proc.poll()) is int
                except Exception:
                    stopped = False
                if stopped:
                    self._prune_isolated_codex_logs()
                else:
                    # Keep ownership of an unconfirmed process for a later close.
                    self._proc = proc

    def _prune_isolated_codex_logs(self) -> None:
        flag = os.environ.get("TRADINGAGENTS_CODEX_PRUNE_HOME_LOGS", "1").strip().lower()
        if flag in _FALSE_VALUES:
            return

        try:
            sqlite_home = self._owned_sqlite_home()
            for path in sqlite_home.glob("logs_*.sqlite*"):
                self._owned_sqlite_home()
                info = path.lstat()
                if (path.is_symlink() or getattr(info, "st_file_attributes", 0) & 0x400
                        or path.resolve().parent != sqlite_home.resolve()):
                    continue
                if path.is_file() and info.st_nlink == 1:
                    path.unlink()
        except (OSError, RuntimeError):
            return

    def account_read(self) -> dict[str, Any]:
        return self.request("account/read", {"refreshToken": False})

    def model_list(self, *, include_hidden: bool = True) -> dict[str, Any]:
        return self.request("model/list", {"includeHidden": include_hidden})

    def invoke(
        self,
        *,
        prompt: str,
        model: str,
        output_schema: dict[str, Any],
        reasoning_effort: str | None,
        summary: str | None,
        personality: str | None,
    ) -> CodexInvocationResult:
        if model.startswith("gpt-6.1"):
            raise CodexModelUnavailableError(f"Retired TradingAgents model: {model}")
        with self._request_lock:
            self.start()
            thread_id = None
            turn_completed = False
            try:
                thread = self.request(
                    "thread/start",
                    {
                        "approvalPolicy": "never",
                        "cwd": self.workspace_dir,
                        "developerInstructions": _TRADINGAGENTS_CODEX_DEVELOPER_INSTRUCTIONS,
                        "ephemeral": True,
                        "model": model,
                        "personality": personality,
                        "sandbox": "read-only",
                        "serviceName": "tradingagents_codex",
                    },
                )
                thread_id = thread["thread"]["id"]
                if thread.get("model", model) != model:
                    raise CodexModelUnavailableError(f"Codex did not select requested model {model}")
                started = self.request(
                    "turn/start",
                    {
                        "threadId": thread_id,
                        "input": [{"type": "text", "text": prompt}],
                        "model": model,
                        "effort": reasoning_effort,
                        "summary": summary,
                        "outputSchema": output_schema,
                    },
                )
                turn_id = started["turn"]["id"]
                final_text, notifications = self._collect_turn(turn_id)
                turn_completed = True
                return CodexInvocationResult(final_text=final_text, notifications=notifications)
            finally:
                if thread_id and self.cleanup_threads and turn_completed:
                    try:
                        self.request("thread/unsubscribe", {"threadId": thread_id})
                    except CodexAppServerError:
                        pass
                elif thread_id and self.cleanup_threads:
                    self.close()

    def request(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        # Only one RPC may own stdout; unmatched response IDs are then stale.
        with self._lock:
            return self._request_locked(method, params)

    def _request_locked(self, method: str, params: dict[str, Any] | None) -> dict[str, Any]:
        request_id = str(uuid.uuid4())
        self._write({"id": request_id, "method": method, "params": params or {}})
        deferred: list[dict[str, Any]] = []
        deadline = self._operation_deadline()

        while True:
            message = self._next_message_before(deadline, method)
            if message.get("id") == request_id:
                self._restore_deferred(deferred)
                if "error" in message:
                    error = message["error"] or {}
                    code = error.get("code")
                    text = error.get("message", "unknown Codex app-server error")
                    raise CodexAppServerError(
                        f"{method} failed ({code}): {text}. stderr_tail={self._stderr_tail()}"
                    )
                result = message.get("result")
                if not isinstance(result, dict):
                    raise CodexAppServerError(f"{method} returned a non-object result: {result!r}")
                return result

            if "method" in message and "id" in message:
                self._handle_server_request(message)
                continue

            if "method" in message:
                deferred.append(message)
            # A response for another ID cannot belong to a future UUID request.

    def _initialize(self) -> None:
        response = self.request(
            "initialize",
            {
                "clientInfo": {
                    "name": self.client_name,
                    "title": self.client_title,
                    "version": self.client_version,
                }
            },
        )
        if not response.get("userAgent"):
            raise CodexAppServerError("Codex initialize response did not include userAgent.")
        self._write({"method": "initialized", "params": {}})

    def _collect_turn(self, turn_id: str) -> tuple[str, list[dict[str, Any]]]:
        notifications: list[dict[str, Any]] = []
        final_messages: list[str] = []
        fallback_messages: list[str] = []
        deadline = self._operation_deadline()

        while True:
            message = self._next_message_before(deadline, f"Codex turn {turn_id}")

            if "method" in message and "id" in message:
                self._handle_server_request(message)
                continue

            if "method" not in message:
                # RPC requests are serialized and none is outstanding during
                # turn collection. Drop late/duplicate replies instead of
                # requeueing them forever and starving stdout notifications.
                continue

            method = message["method"]
            params = message.get("params", {})
            notifications.append(message)
            if method == "model/rerouted":
                raise CodexModelUnavailableError("Codex rerouted the requested research model")

            if (
                method == "item/completed"
                and isinstance(params, dict)
                and params.get("turnId") == turn_id
            ):
                item = params.get("item", {})
                if isinstance(item, dict) and item.get("type") == "agentMessage":
                    text = str(item.get("text", ""))
                    if item.get("phase") == "final_answer":
                        final_messages.append(text)
                    else:
                        fallback_messages.append(text)
                continue

            if method == "turn/completed" and isinstance(params, dict):
                turn = params.get("turn", {})
                if isinstance(turn, dict) and turn.get("id") == turn_id:
                    status = turn.get("status")
                    if status == "failed":
                        error = turn.get("error", {})
                        message_text = error.get("message") if isinstance(error, dict) else None
                        raise CodexAppServerError(
                            message_text or f"Codex turn {turn_id} failed without an error message."
                        )
                    break

        if final_messages:
            return final_messages[-1], notifications
        if fallback_messages:
            return fallback_messages[-1], notifications
        raise CodexStructuredOutputError("Codex turn completed without an assistant message.")

    def _operation_deadline(self) -> float | None:
        if self.request_timeout <= 0:
            return None
        return time.monotonic() + self.request_timeout

    def _next_message_before(self, deadline: float | None, operation: str) -> dict[str, Any]:
        timeout = self._remaining_timeout(deadline, operation)
        try:
            return self._next_message(timeout)
        except CodexAppServerTimeoutError as exc:
            # timeout is the remaining queue-wait slice, not the operation's
            # configured budget. Report the latter even for a tiny final slice.
            raise CodexAppServerTimeoutError(
                f"Timed out waiting for {operation} after {self.request_timeout:g}s. "
                f"stderr_tail={self._stderr_tail()}"
            ) from exc

    def _remaining_timeout(self, deadline: float | None, operation: str) -> float | None:
        if deadline is None:
            return None
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise CodexAppServerTimeoutError(
                f"Timed out waiting for {operation} after {self.request_timeout:g}s. "
                f"stderr_tail={self._stderr_tail()}"
            )
        return remaining

    def _handle_server_request(self, message: dict[str, Any]) -> None:
        try:
            self._write({"id": message["id"], "result": {}})
        except Exception:
            pass

    def _write(self, payload: dict[str, Any]) -> None:
        if self._proc is None or self._proc.stdin is None:
            raise CodexAppServerError("Codex app-server is not running.")
        try:
            self._proc.stdin.write(json.dumps(payload) + "\n")
            self._proc.stdin.flush()
        except OSError as exc:
            raise CodexAppServerError(
                f"Failed to write to Codex app-server: {exc}. stderr_tail={self._stderr_tail()}"
            ) from exc

    def _next_message(self, timeout: float | None) -> dict[str, Any]:
        if self._pending:
            return self._pending.popleft()

        deadline = None if timeout is None else time.monotonic() + max(0.0, timeout)
        while True:
            native_tool_error = self._native_tool_policy_error()
            if native_tool_error:
                raise CodexAppServerError(
                    "Codex attempted to use a native tool that TradingAgents does not permit. "
                    f"{native_tool_error}. Return JSON directly or use only the host JSON tool_calls interface."
                )

            wait_timeout = 5.0
            if deadline is not None:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise CodexAppServerTimeoutError(
                        f"Timed out waiting for Codex app-server after {timeout}s. stderr_tail={self._stderr_tail()}"
                    )
                wait_timeout = min(wait_timeout, remaining)

            try:
                message = self._stdout_queue.get(timeout=wait_timeout)
                break
            except queue.Empty:
                continue

        if message is None:
            raise CodexAppServerError(
                f"Codex app-server closed unexpectedly. stderr_tail={self._stderr_tail()}"
            )
        return message

    def _start_reader_threads(self) -> None:
        assert self._proc is not None
        assert self._proc.stdout is not None
        assert self._proc.stderr is not None

        def _read_stdout() -> None:
            stdout = self._proc.stdout
            assert stdout is not None
            for line in stdout:
                line = line.strip()
                if not line:
                    continue
                try:
                    payload = json.loads(line)
                except json.JSONDecodeError:
                    self._stderr_lines.append(f"invalid_json_stdout={line}")
                    continue
                if isinstance(payload, dict):
                    self._stdout_queue.put(payload)
            self._stdout_queue.put(None)

        def _read_stderr() -> None:
            stderr = self._proc.stderr
            assert stderr is not None
            for line in stderr:
                self._stderr_lines.append(line.rstrip())

        self._reader_thread = threading.Thread(target=_read_stdout, daemon=True)
        self._stderr_thread = threading.Thread(target=_read_stderr, daemon=True)
        self._reader_thread.start()
        self._stderr_thread.start()

    def _stderr_tail(self) -> str:
        return "\n".join(list(self._stderr_lines)[-40:])

    def _native_tool_policy_error(self) -> str:
        for line in reversed(self._stderr_lines):
            lowered = line.lower()
            if any(pattern in lowered for pattern in _NATIVE_TOOL_BLOCK_PATTERNS):
                return line
        return ""

    def _restore_deferred(self, deferred: list[dict[str, Any]]) -> None:
        for message in reversed(deferred):
            self._pending.appendleft(message)
