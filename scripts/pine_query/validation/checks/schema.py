"""SchemaCheck — validate pine_semantic.json via platform module."""

import os
import subprocess
import sys
from . import CheckResult


class SchemaCheck:
    name = "schema"
    priority = 20
    requires = ["semantic_raw"]
    produces = "semantic_validated"

    def run(self, workspace: str, artifacts: dict) -> CheckResult:
        out = os.path.join(workspace, "pine_semantic.json")
        if not os.path.exists(out):
            return CheckResult(
                name=self.name, passed=False, status="SKIPPED",
                details={}, error="pine_semantic.json not found")

        try:
            result = subprocess.run(
                [sys.executable, "-m", "scripts.validate_semantic",
                 "--file", out],
                capture_output=True, text=True, timeout=60, cwd=workspace)
        except subprocess.TimeoutExpired:
            return CheckResult(
                name=self.name, passed=False, status="ERROR",
                details={}, error="Schema validator timed out (60s)")
        except FileNotFoundError:
            return CheckResult(
                name=self.name, passed=False, status="ERROR", details={},
                error="scripts.validate_semantic not found — install pine-semantic-platform")

        if result.returncode != 0:
            return CheckResult(
                name=self.name, passed=False, status="FAIL",
                details={"rc": result.returncode, "stderr": result.stderr[-2000:]},
                error="Schema validation failed")

        return CheckResult(
            name=self.name, passed=True, status="PASS",
            details={"rc": 0, "file": out})
