"""nedo Lobotomy Labs plugin: run the NeDO GPU solver checks and report the real output.

Surfaces:

* slash command ``/nedo info|parity|profile|bench [--steps N]``
* CLI subcommand ``lobotomy nedo ...`` (passthrough to the Rust binary ``nedo-cli``)
* dashboard route ``POST /api/plugins/nedo/run {command, steps?}`` in ``dashboard/plugin_api.py``
* dashboard page ``/nedo`` and native desktop page with a sidebar entry labelled *NeDO*.

The plugin is thin glue: the Rust binary ``nedo-cli`` does all the work.
"""

from __future__ import annotations

import argparse
import shlex
import subprocess
import sys
from typing import Any

from . import nedo as logic

USAGE = (
    "Usage: /nedo info|parity|profile|bench [--steps N]\n"
    "  info:     GPU adapter, compute tier and cooperative-matrix configs\n"
    "  parity:   3-step numerical parity against the PyTorch reference (PASS/FAIL)\n"
    "  profile:  per-stage GPU timings\n"
    f"  bench:    eight timed workloads (--steps 1..{logic.MAX_STEPS}, default {logic.DEFAULT_STEPS})\n"
)


def _slash(raw_args: str = "") -> str:
    try:
        tokens = shlex.split((raw_args or "").strip())
    except ValueError as exc:
        return f"nedo: {exc}\n{USAGE}"
    if not tokens or tokens[0] in ("help", "-h", "--help"):
        return USAGE
    command, steps, i = tokens[0], None, 1
    while i < len(tokens):
        tok = tokens[i]
        if tok == "--steps" and i + 1 < len(tokens):
            steps = tokens[i + 1]
            i += 2
            continue
        if tok.startswith("--steps="):
            steps = tok.split("=", 1)[1]
        else:
            return f"nedo: unexpected argument {tok!r}\n{USAGE}"
        i += 1
    return logic.format_report(logic.run(command, steps))


def _cli_setup(parser: Any) -> None:
    parser.add_argument("rest", nargs=argparse.REMAINDER, help="info|parity|profile|bench [--steps N]")


def _cli_run(args: Any) -> None:
    tokens = [str(t) for t in (getattr(args, "rest", None) or [])]
    if not tokens or tokens[0] in ("help", "-h", "--help"):
        print(USAGE)
        return
    if tokens[0] not in logic.COMMANDS:
        print(f"nedo: unknown command {tokens[0]!r}\n{USAGE}", file=sys.stderr)
        raise SystemExit(2)
    binary = logic.find_binary()
    if not binary:
        print(logic.INSTALL_HOWTO, file=sys.stderr)
        raise SystemExit(2)
    raise SystemExit(subprocess.run([binary, *tokens], check=False).returncode)


def register(ctx: Any) -> None:
    ctx.register_command(
        "nedo",
        _slash,
        description="Run NeDO GPU cloth solver info, parity, profile or bench",
        args_hint="info|parity|profile|bench [--steps N]",
    )
    ctx.register_cli_command(
        "nedo", "Run the NeDO GPU cloth and soft-body solver checks", _cli_setup, _cli_run
    )
