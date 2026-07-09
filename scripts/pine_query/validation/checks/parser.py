"""ParserCheck — verify pine_semantic.json exists and is valid JSON."""

import json
import os
from . import CheckResult


class ParserCheck:
    name = "parser"
    priority = 10
    requires = []
    produces = "semantic_raw"

    def run(self, workspace: str, artifacts: dict) -> CheckResult:
        out = os.path.join(workspace, "pine_semantic.json")
        if not os.path.exists(out):
            return CheckResult(
                name=self.name, passed=False, status="ERROR",
                details={"expected": out},
                error="pine_semantic.json not found — run pine-extract first")

        try:
            with open(out) as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            return CheckResult(
                name=self.name, passed=False, status="FAIL",
                details={}, error=f"Invalid pine_semantic.json: {e}")

        required = ["schema", "file_count", "files", "totals"]
        missing = [k for k in required if k not in data]
        if missing:
            return CheckResult(
                name=self.name, passed=False, status="FAIL",
                details={"missing_keys": missing},
                error=f"pine_semantic.json missing keys: {missing}")

        if data.get("file_count", 0) == 0:
            return CheckResult(
                name=self.name, passed=False, status="FAIL",
                details={"file_count": 0},
                error="pine_semantic.json has zero files parsed")

        return CheckResult(
            name=self.name, passed=True, status="PASS",
            details={
                "file_count": data["file_count"],
                "totals": data.get("totals", {}),
                "schema": data.get("schema", ""),
                "path": out,
            })
