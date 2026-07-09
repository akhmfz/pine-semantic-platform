"""ContextCheck — verify context assembly imports work."""

from . import CheckResult


class ContextCheck:
    name = "context"
    priority = 50
    requires = ["graph"]
    produces = "context_result"

    def run(self, workspace: str, artifacts: dict) -> CheckResult:
        try:
            from scripts.pine_query import SemanticDB
            from scripts.pine_query.context import ContextAssembler
            db = SemanticDB(workspace)
            ctx = ContextAssembler(db)
            result = ctx.assemble("Sanity check", profile_name="review")
            if not result.get("compiled_prompt"):
                return CheckResult(
                    name=self.name, passed=False, status="FAIL",
                    details={}, error="Context assembly returned empty prompt")
        except Exception as e:
            return CheckResult(
                name=self.name, passed=False, status="ERROR",
                details={}, error=f"Context assembly failed: {e}")

        return CheckResult(
            name=self.name, passed=True, status="PASS",
            details={"status": "ContextAssembler loads and runs"})
