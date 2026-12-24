"""Sandboxed Bash and persistent Python for agents (macOS sandbox-exec, Linux bubblewrap).

The paper runs each actor in an isolated container with no network, no access to
the opponent process, credentials, held-out evaluations or other runs (Section 3.1).
On macOS the boundary is a sandbox-exec profile; on Linux it is bubblewrap (`bwrap`)
with `--unshare-net` and explicit read-only / read-write bind mounts. In both cases
the environment is emptied so API keys never reach agent code.

The restricted builtins in the Python child mirror the paper's "Python imports
and direct filesystem access are unavailable"; they are a convention for the
agent, not the security boundary.
"""

import json
import os
import shutil
import signal
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

MAX_OUTPUT = 20_000  # characters of stdout/stderr returned to the model
_BASE_PYTHON = Path(sys.base_prefix) / "bin" / "python3"
_REPO_ROOT = Path(__file__).resolve().parent.parent
_CHILD = Path(__file__).with_name("_python_child.py").read_text()
_DEFAULT_HIDDEN = ("/Users", "/opt/homebrew", "/usr/local", "/tmp", "/private/tmp")
_LINUX_RO_SYSTEM = ("/usr", "/bin", "/lib", "/lib64", "/etc/alternatives", "/etc/ld.so.cache",
                    "/etc/ld.so.conf", "/etc/ld.so.conf.d")


def _real(path) -> str:
    return str(Path(path).resolve())


def sandbox_profile(readable, writable, hidden=()) -> str:
    """SBPL profile. Later rules override earlier ones.

    Denies reads under /Users, /opt/homebrew, /usr/local, /tmp, the repository
    root, and any explicit `hidden` paths (blocking access to external binaries
    like gnugo and repo source/data), then re-allows only `readable`, `writable`,
    and `sys.base_prefix`. Parent folders of allowed paths get metadata access
    only (stat, not listing or reading), which `mkdir -p` and `cd` need for
    absolute paths.
    """
    hidden = sorted({*_DEFAULT_HIDDEN, _real(_REPO_ROOT), *map(_real, hidden)})
    allowed = [_real(p) for p in [*readable, *writable, sys.base_prefix]]
    parents = sorted({str(a) for p in allowed for a in Path(p).parents if str(a) != "/"})
    deny_read = " ".join(f'(subpath "{p}")' for p in hidden)
    allow_read = " ".join(f'(subpath "{p}")' for p in allowed)
    allow_meta = " ".join(f'(literal "{p}")' for p in parents)
    allow_write = " ".join(f'(subpath "{_real(p)}")' for p in writable)
    return (
        "(version 1)(allow default)(deny network*)"
        "(deny file-write*)"
        f'(allow file-write* (literal "/dev/null") {allow_write})'
        f"(deny file-read* {deny_read})"
        f"(allow file-read* {allow_read})"
        + (f"(allow file-read-metadata {allow_meta})" if parents else "")
    )


def _clip(text: str) -> str:
    if len(text) <= MAX_OUTPUT:
        return text
    return text[:MAX_OUTPUT] + f"\n[... {len(text) - MAX_OUTPUT} characters cut]"


def _env(home: Path) -> dict:
    return {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": _real(home), "PWD": _real(home), "LANG": "en_US.UTF-8"}


@dataclass(frozen=True)
class ToolResult:
    output: str
    exit_code: int
    timed_out: bool = False


def bwrap_command(argv, cwd, readable, writable, *, bwrap: str | None = None,
                  gnugo_path: str | None = None) -> list[str]:
    """Linux bubblewrap command: unshared network, private /tmp, explicit bind mounts only.

    Because bubblewrap starts from an empty rootfs, /home, /root, the repo root, and
    any hidden run directories are invisible unless explicitly listed in `readable` or
    `writable`. If `gnugo` lives under a mounted system dir (e.g. /usr/games/gnugo),
    it is masked over with /dev/null so agents cannot invoke the Go opponent.
    """
    exe = bwrap or shutil.which("bwrap")
    if not exe:
        raise RuntimeError("bubblewrap (bwrap) not found; install it with `sudo apt install bubblewrap`")
    cmd = [exe, "--unshare-net", "--die-with-parent", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp"]
    for sys_dir in _LINUX_RO_SYSTEM:
        if os.path.exists(sys_dir):
            cmd += ["--ro-bind", sys_dir, sys_dir]
    # Mask gnugo if installed inside a read-only system directory such as /usr/games or /usr/bin.
    gg = gnugo_path if gnugo_path is not None else shutil.which("gnugo")
    if gg and any(gg == d or gg.startswith(d + "/") for d in _LINUX_RO_SYSTEM):
        cmd += ["--ro-bind", "/dev/null", gg]
    for p in dict.fromkeys([_real(sys.base_prefix), *(_real(x) for x in readable)]):
        cmd += ["--ro-bind", p, p]
    for p in dict.fromkeys(_real(x) for x in writable):
        cmd += ["--bind", p, p]
    cmd += ["--chdir", _real(cwd), "--", *argv]
    return cmd


def _sandbox_argv(argv, cwd, readable, writable, hidden=()) -> list[str]:
    if sys.platform == "darwin":
        return ["/usr/bin/sandbox-exec", "-p", sandbox_profile(readable, writable, hidden), *argv]
    if sys.platform.startswith("linux"):
        return bwrap_command(argv, cwd, readable, writable)
    raise NotImplementedError(f"unsupported sandbox platform: {sys.platform}")


def run_bash(command: str, cwd, readable, writable, timeout: float, hidden=()) -> ToolResult:
    proc = subprocess.Popen(
        _sandbox_argv(["/bin/bash", "-c", command], cwd, readable, writable, hidden),
        cwd=_real(cwd),
        env=_env(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        start_new_session=True,
    )
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        out, _ = proc.communicate()
        return ToolResult(_clip(out or ""), -9, timed_out=True)
    return ToolResult(_clip(out), proc.returncode)


class PythonTimeout(Exception):
    pass


class PythonExited(RuntimeError):
    """The sandboxed interpreter died during a call (not by our timeout)."""


class PythonSession:
    """A persistent sandboxed interpreter whose game_api calls reach `api`.

    `api(method, args)` runs in this (trusted) process. `loadable` are the
    directories load_python(path) may read from.
    """

    def __init__(self, api, cwd, readable, writable, loadable, hidden=()):
        self.api = api
        self.proc = subprocess.Popen(
            _sandbox_argv([str(_BASE_PYTHON), "-I", "-S", "-c", _CHILD], cwd, readable, writable, hidden),
            cwd=_real(cwd),
            env=_env(cwd),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            start_new_session=True,
        )
        self._send({"op": "init", "loadable": [_real(p) for p in loadable]})
        self._read()

    def _send(self, message):
        try:
            self.proc.stdin.write(json.dumps(message) + "\n")
            self.proc.stdin.flush()
        except OSError:  # BrokenPipeError: the child is gone
            raise PythonExited("python sandbox exited") from None

    def _read(self):
        line = self.proc.stdout.readline()
        if not line:
            raise PythonExited("python sandbox exited")
        return json.loads(line)

    def run(self, code: str, timeout: float) -> ToolResult:
        """Execute `code`; serve game_api calls until the child reports done."""
        import threading

        expired = threading.Event()

        def on_timeout():
            expired.set()
            self._kill()

        timer = threading.Timer(timeout, on_timeout)
        timer.start()
        try:
            self._send({"op": "exec", "code": code})
            while True:
                msg = self._read()
                if msg["op"] == "api":
                    try:
                        reply = {"ok": True, "value": self.api(msg["method"], msg["args"])}
                    except Exception as exc:  # reported to the agent, not raised here
                        reply = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
                    self._send(reply)  # the timer may have killed the child during a slow api call
                elif msg["op"] == "done":
                    return ToolResult(_clip(msg["output"]), 0 if msg["ok"] else 1)
        except (PythonExited, ValueError):
            if expired.is_set():
                raise PythonTimeout(f"python call exceeded {timeout:g} s") from None
            raise
        finally:
            timer.cancel()

    @property
    def alive(self) -> bool:
        return self.proc.poll() is None

    def _kill(self):
        if self.alive:
            os.killpg(self.proc.pid, signal.SIGKILL)

    def close(self):
        self._kill()
        self.proc.wait()
