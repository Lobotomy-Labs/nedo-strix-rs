"""Logic for the nedo Lobotomy Labs plugin: thin wrapper over the Rust `nedo-cli` binary.

Every subprocess call uses an argv list (never a shell) and only the four fixed subcommands.
Every function returns ``{"ok": True, "data": ...}`` or ``{"ok": False, "error": ..., "hint": ...}``
so the slash command, dashboard route and tests share one shape.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

BIN_NAME = "nedo-cli"
COMMANDS = ("info", "parity", "profile", "bench")
# bench runs eight workloads; 107 ms/step on the 150K-vertex one means 200 steps is minutes, so cap it.
MAX_STEPS = 200
DEFAULT_STEPS = 30
TIMEOUTS = {"info": 60, "parity": 120, "profile": 300, "bench": 600}

INSTALL_HOWTO = (
    "nedo-cli is not installed. Install nedo-strix-rs from a clone with `sh install.sh` "
    "(needs Rust and a Vulkan GPU driver), then run `nedo-cli info`."
)
NO_GPU_HINT = (
    "nedo-cli found no usable Vulkan adapter. Install the GPU's Vulkan driver (vulkaninfo should "
    "list a device); cooperative-matrix tiers need a recent NVIDIA/AMD driver, otherwise the f32 "
    "tier is used."
)


def find_binary() -> str | None:
    """Locate `nedo-cli`: $NEDO_CLI_BIN, PATH, then ~/.local/bin."""
    env = os.environ.get("NEDO_CLI_BIN", "").strip()
    if env and Path(env).is_file() and os.access(env, os.X_OK):
        return env
    found = shutil.which(BIN_NAME)
    if found:
        return found
    local = Path.home() / ".local" / "bin" / BIN_NAME
    if local.is_file() and os.access(local, os.X_OK):
        return str(local)
    return None


def _steps(value: Any) -> int | None:
    if value in (None, ""):
        return DEFAULT_STEPS
    try:
        n = int(value)
    except (TypeError, ValueError):
        return None
    return n if 1 <= n <= MAX_STEPS else None


def run(command: str, steps: Any = None) -> dict[str, Any]:
    """Run one fixed nedo-cli subcommand and return its stdout text."""
    if command not in COMMANDS:
        return {"ok": False, "error": f"unknown command {command!r}: use one of {', '.join(COMMANDS)}"}
    args = [command]
    if command == "bench":
        n = _steps(steps)
        if n is None:
            return {"ok": False, "error": f"invalid steps {steps!r}: use 1..{MAX_STEPS}"}
        args += ["--steps", str(n)]
    binary = find_binary()
    if not binary:
        return {"ok": False, "error": "nedo-cli binary not found", "hint": INSTALL_HOWTO}
    timeout = TIMEOUTS[command]
    try:
        proc = subprocess.run(
            [binary, *args], capture_output=True, text=True, timeout=timeout, check=False
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"nedo-cli {command} timed out after {timeout}s"}
    except OSError as exc:
        return {"ok": False, "error": f"could not run nedo-cli: {exc}", "hint": INSTALL_HOWTO}
    out = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()
    if proc.returncode != 0:
        detail = (err or out)[-400:]
        res: dict[str, Any] = {
            "ok": False,
            "error": f"nedo-cli {command} exited {proc.returncode}: {detail}",
        }
        if "adapter" in detail.lower():
            res["hint"] = NO_GPU_HINT
        return res
    if command == "parity" and "PARITY PASS" not in out:
        return {"ok": False, "error": "nedo-cli parity exited 0 but did not print PARITY PASS", "output": out}
    return {"ok": True, "data": {"command": command, "output": out, "args": args}}


def format_report(result: dict[str, Any]) -> str:
    if not result.get("ok"):
        text = f"nedo failed: {result.get('error')}"
        if result.get("hint"):
            text += f"\n{result['hint']}"
        return text
    return str(result["data"]["output"])
