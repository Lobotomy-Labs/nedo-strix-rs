"""Python unit tests for the nedo Lobotomy Labs plugin (logic, slash command, route).

Run with: python3 -m unittest discover -s tests -p 'test_plugin.py' -v
No GPU needed: a temp fake binary stands in for nedo-cli, so the silent-failure cases (missing
binary, no adapter, timeout, parity that exits 0 without PARITY PASS) are all exercised.
"""

from __future__ import annotations

import importlib.util
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
PLUGIN_DIR = ROOT / "plugin"


def _load(name: str, path: Path, package_dir: Path | None = None):
    spec = importlib.util.spec_from_file_location(
        name, path, submodule_search_locations=[str(package_dir)] if package_dir else None
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _fake(tmp: Path, body: str) -> Path:
    path = tmp / "nedo-cli"
    path.write_text("#!/bin/sh\n" + body + "\n")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


class LogicTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.logic = _load("nedo_logic_test", PLUGIN_DIR / "nedo.py")
        self.env = mock.patch.dict(os.environ, {"NEDO_CLI_BIN": ""})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def use(self, body: str):
        os.environ["NEDO_CLI_BIN"] = str(_fake(self.dir, body))

    def test_missing_binary_names_the_install_step(self):
        with mock.patch.object(self.logic, "find_binary", return_value=None):
            res = self.logic.run("info")
        self.assertFalse(res["ok"])
        self.assertIn("install.sh", res["hint"])

    def test_unknown_command_is_refused_before_any_process_runs(self):
        with mock.patch.object(subprocess, "run") as run:
            res = self.logic.run("info; rm -rf /")
        self.assertFalse(res["ok"])
        run.assert_not_called()

    def test_info_returns_stdout(self):
        self.use("echo 'Tier     : wmma-16x16x16'")
        res = self.logic.run("info")
        self.assertTrue(res["ok"])
        self.assertIn("wmma-16x16x16", res["data"]["output"])

    def test_bench_passes_steps_as_separate_argv(self):
        self.use('echo "$@"')
        res = self.logic.run("bench", "7")
        self.assertEqual(res["data"]["output"], "bench --steps 7")

    def test_bench_steps_are_bounded(self):
        for bad in (0, -1, 201, "x", 1.5e9):
            self.assertFalse(self.logic.run("bench", bad)["ok"], bad)
        self.use("echo ok")
        self.assertTrue(self.logic.run("bench", 200)["ok"])

    def test_no_adapter_failure_carries_the_driver_hint(self):
        self.use("echo 'no suitable adapter found' >&2; exit 101")
        res = self.logic.run("info")
        self.assertFalse(res["ok"])
        self.assertIn("exited 101", res["error"])
        self.assertIn("Vulkan", res["hint"])

    def test_parity_without_pass_marker_is_a_failure_even_at_exit_0(self):
        self.use("echo 'Step 0: max_upd_err=1.0'")
        res = self.logic.run("parity")
        self.assertFalse(res["ok"])
        self.assertIn("PARITY PASS", res["error"])

    def test_parity_with_marker_passes(self):
        self.use("echo '  PARITY PASS!'")
        self.assertTrue(self.logic.run("parity")["ok"])

    def test_timeout_is_reported_not_hung(self):
        self.use("echo ok")
        with mock.patch.object(
            subprocess, "run", side_effect=subprocess.TimeoutExpired(cmd="nedo-cli", timeout=1)
        ):
            res = self.logic.run("profile")
        self.assertFalse(res["ok"])
        self.assertIn("timed out", res["error"])


class SlashTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pkg = _load("nedo_plugin_test", PLUGIN_DIR / "__init__.py", PLUGIN_DIR)
        os.environ["NEDO_CLI_BIN"] = str(_fake(Path(self.tmp.name), 'echo "$@"'))

    def tearDown(self):
        os.environ.pop("NEDO_CLI_BIN", None)
        self.tmp.cleanup()

    def test_empty_shows_usage(self):
        self.assertIn("Usage: /nedo", self.pkg._slash(""))

    def test_bench_steps_flag(self):
        self.assertEqual(self.pkg._slash("bench --steps 5"), "bench --steps 5")
        self.assertEqual(self.pkg._slash("bench --steps=6"), "bench --steps 6")

    def test_bad_command_and_stray_argument_are_reported(self):
        self.assertIn("unknown command", self.pkg._slash("nope"))
        self.assertIn("unexpected argument", self.pkg._slash("info extra"))

    def test_register_declares_slash_and_cli(self):
        ctx = mock.Mock()
        self.pkg.register(ctx)
        self.assertEqual(ctx.register_command.call_args[0][0], "nedo")
        self.assertEqual(ctx.register_cli_command.call_args[0][0], "nedo")


class RouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import fastapi  # noqa: F401
        except ImportError:
            raise unittest.SkipTest("fastapi not installed")
        cls.api = _load("nedo_api_test", PLUGIN_DIR / "dashboard" / "plugin_api.py")

    def test_empty_body_is_400(self):
        res = self.api.nedo_run(None)
        self.assertEqual(res.status_code, 400)

    def test_missing_binary_is_503(self):
        with mock.patch.dict(os.environ, {"NEDO_CLI_BIN": "", "PATH": "/nonexistent", "HOME": "/nonexistent"}):
            res = self.api.nedo_run({"command": "info"})
        self.assertEqual(res.status_code, 503)


if __name__ == "__main__":
    unittest.main()
