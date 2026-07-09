"""GraphCheck — verify graphify-out/graph.json exists and has nodes."""

import json
import os
from . import CheckResult


class GraphCheck:
    name = "graph"
    priority = 30
    requires = ["semantic_validated"]
    produces = "graph"

    def run(self, workspace: str, artifacts: dict) -> CheckResult:
        graph_path = os.path.join(workspace, "graphify-out", "graph.json")
        if not os.path.exists(graph_path):
            return CheckResult(
                name=self.name, passed=False, status="ERROR",
                details={"expected": graph_path},
                error="graphify-out/graph.json not found — run graphify first")

        try:
            with open(graph_path) as f:
                graph = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            return CheckResult(
                name=self.name, passed=False, status="FAIL",
                details={}, error=f"graph.json unreadable: {e}")

        nodes = graph.get("nodes", graph.get("elements", []))
        if not isinstance(nodes, list) or len(nodes) == 0:
            return CheckResult(
                name=self.name, passed=False, status="FAIL",
                details={"node_count": len(nodes) if isinstance(nodes, list) else -1},
                error="Graph has zero nodes")

        return CheckResult(
            name=self.name, passed=True, status="PASS",
            details={"node_count": len(nodes), "path": graph_path})
