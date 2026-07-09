"""GoldenCheck — run golden tests from platform test suite."""

import os
import subprocess
import sys
from . import CheckResult


class GoldenCheck:
    name = "golden"
    priority = 40
    requires = ["graph"]
    produces = "golden_result"

    def run(self, workspace: str, artifacts: dict) -> CheckResult:
        runner = "tests.run_golden"
        try:
            result = subprocess.run(
                [sys.executable, "-m", runner, "--project",
                 os.path.basename(workspace)],
                capture_output=True, text=True, timeout=120, cwd=workspace)
        except subprocess.TimeoutExpired:
            return CheckResult(
                name=self.name, passed=False, status="ERROR",
                details={}, error="Golden tests timed out (120s)")
        except FileNotFoundError:
            return CheckResult(
                name=self.name, passed=False, status="ERROR", details={},
                error=f"{runner} not found — install pine-semantic-platform")

        passed = result.returncode == 0
        status = "PASS" if passed else "FAIL"
        return CheckResult(
            name=self.name, passed=passed, status=status,
            details={
                "rc": result.returncode,
                "stdout": result.stdout[-1000:] if not passed else "",
                "stderr": result.stderr[-1000:] if not passed else "",
            })
