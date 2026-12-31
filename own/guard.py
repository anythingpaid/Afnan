"""Own anti-tamper / guard for Afnan (anythingpaid).

Replaces the original's native initializer + libghostguard.so with pure
Python. No native .so, no hidden binary, no server.

Checks (best effort, honest limits in README):
- TracerPid: refuse to run under a debugger (read /proc/self/status).
- Environment stripping: LD_PRELOAD / LD_AUDIT / LD_LIBRARY_PATH /
  HTTP_PROXY / HTTPS_PROXY are removed at startup (they are hooking /
  interception vectors; a proxy configured in proxies.txt is unaffected).
- Integrity: SHA-256 manifest of this package's own .py files
  (tools/gen_key.py can also write it; see build_manifest()).
- Watchdog: background thread re-checks TracerPid every 30 s.
- wipe_secrets_from_ram(): overwrite a mutable buffer before dropping it.
"""
from __future__ import annotations

import hashlib
import os
import sys
import threading
import time

PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))
MANIFEST_NAME = "integrity-manifest.json"
STRIPPED_ENV = ("LD_PRELOAD", "LD_AUDIT", "LD_LIBRARY_PATH",
                "HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy")
_TRACER_CHECKED = False


def tracer_pid() -> int:
    """TracerPid from /proc/self/status; -1 if unreadable (non-Linux)."""
    try:
        with open("/proc/self/status") as f:
            for line in f:
                if line.startswith("TracerPid:"):
                    return int(line.split(":", 1)[1].strip())
    except (OSError, ValueError):
        return -1
    return -1


def is_traced() -> bool:
    pid = tracer_pid()
    return pid > 0


def strip_hook_env() -> list[str]:
    removed = []
    for name in STRIPPED_ENV:
        if name in os.environ:
            del os.environ[name]
            removed.append(name)
    return removed


def anti_debug() -> bool:
    """True if clean. False if a debugger is attached."""
    return not is_traced()


def anti_hook() -> list[str]:
    """Strip hooking env vars. Returns the names removed."""
    return strip_hook_env()


def anti_piping() -> bool:
    """Refuse to run with stdout piped to a non-terminal in a suspicious way.

    Honest limit: this only detects a plain pipe; it is not a sandbox.
    Returns True if output looks interactive or explicitly allowed.
    """
    if os.environ.get("AFNAN_ALLOW_PIPE") == "1":
        return True
    try:
        return sys.stdout.isatty()
    except Exception:
        return True


def punish(reason: str) -> None:
    """Fail closed: print the reason and exit. No data is wiped, no
    device is harmed — the original's 'punish' behaviour is NOT copied."""
    print(f"[!] FATAL: {reason}", file=sys.stderr)
    print("[!] Afnan stopped. Restart without a debugger attached.",
          file=sys.stderr)
    raise SystemExit(2)


def verify_runtime() -> None:
    """Run at startup: strip env, check tracer, fail closed if traced."""
    anti_hook()
    if not anti_debug():
        punish("Dynamic tracing detected (TracerPid != 0).")


def file_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest() -> dict:
    """Hash every .py file in this package + AFNAN1 and write the manifest."""
    import json
    manifest = {}
    for name in sorted(os.listdir(PACKAGE_DIR)):
        if name.endswith(".py") or name == "AFNAN1":
            full = os.path.join(PACKAGE_DIR, name)
            if os.path.isfile(full):
                manifest[name] = file_sha256(full)
    with open(os.path.join(PACKAGE_DIR, MANIFEST_NAME), "w") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
    return manifest


def verify_integrity() -> tuple[bool, list[str]]:
    """Check files against the manifest. No manifest -> (True, []) with
    the caller warned; a manifest is written by build_manifest() at
    release time, never at first run on a user device."""
    import json
    path = os.path.join(PACKAGE_DIR, MANIFEST_NAME)
    if not os.path.exists(path):
        return True, ["no integrity manifest present (dev build)"]
    try:
        with open(path) as f:
            manifest = json.load(f)
    except (OSError, ValueError):
        return False, ["integrity manifest unreadable"]
    bad = []
    for name, expected in manifest.items():
        full = os.path.join(PACKAGE_DIR, name)
        if not os.path.exists(full):
            bad.append(f"missing: {name}")
        elif file_sha256(full) != expected:
            bad.append(f"changed: {name}")
    return (not bad), bad


def wipe_secrets_from_ram(buffer: bytearray) -> None:
    """Overwrite a mutable secret buffer in place, then clear it."""
    for i in range(len(buffer)):
        buffer[i] = 0
    del buffer[:]


class Watchdog(threading.Thread):
    """Background monitor: re-checks TracerPid, exits if traced."""

    def __init__(self, interval: float = 30.0):
        super().__init__(daemon=True, name="afnan-watchdog")
        self.interval = interval
        self._stop = threading.Event()

    def run(self) -> None:
        while not self._stop.wait(self.interval):
            if is_traced():
                print("[!] FATAL: debugger attached during run.",
                      file=sys.stderr)
                os._exit(2)

    def stop(self) -> None:
        self._stop.set()


def start_watchdog(interval: float = 30.0) -> Watchdog:
    watchdog = Watchdog(interval)
    watchdog.start()
    return watchdog


def check_startup() -> None:
    """Full startup guard: env strip + tracer + integrity report."""
    global _TRACER_CHECKED
    verify_runtime()
    _TRACER_CHECKED = True
    ok, problems = verify_integrity()
    if not ok:
        punish("integrity check failed: " + "; ".join(problems))
