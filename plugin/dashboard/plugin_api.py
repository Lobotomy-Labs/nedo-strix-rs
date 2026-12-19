"""Dashboard backend for the nedo plugin.

POST /api/plugins/nedo/run {command: info|parity|profile|bench, steps?}
    -> {command, output, args}

Every answer comes from the Rust binary `nedo-cli` (nedo-strix-rs); this module only validates the
request shape and forwards it. A missing binary returns 503 with install steps.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Body
from fastapi.responses import JSONResponse

router = APIRouter()

_PLUGIN_DIR = Path(__file__).resolve().parent.parent
_LOGIC: Any = None


def _logic() -> Any:
    global _LOGIC
    if _LOGIC is not None:
        return _LOGIC
    name = "nedo_plugin_logic"
    if name in sys.modules:
        _LOGIC = sys.modules[name]
        return _LOGIC
    spec = importlib.util.spec_from_file_location(name, _PLUGIN_DIR / "nedo.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("nedo: nedo.py not found beside the dashboard dir")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    _LOGIC = mod
    return mod


@router.post("/run")
def nedo_run(body: dict[str, Any] | None = Body(default=None)) -> Any:
    """Run one fixed nedo-cli subcommand."""
    payload = body if isinstance(body, dict) else {}
    res = _logic().run(str(payload.get("command") or ""), payload.get("steps"))
    if res.get("ok"):
        return JSONResponse(status_code=200, content=res["data"])
    return JSONResponse(status_code=503 if res.get("hint") else 400, content=res)
