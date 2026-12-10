from langgraph.graph.state import CompiledStateGraph
from schemas import FileReviewResult, WorkerFlowState
from collections.abc import Iterator
import difflib

class PRBatchRunner:
    def __init__(self, graph: CompiledStateGraph):
        self.graph = graph

    # bystlem men el github client el files
    def process_files(self, files: dict[str, str], goal: str) -> Iterator[FileReviewResult]:
        for filename, code in files.items():
            if not code.strip():
                continue

            state = WorkerFlowState(original_code=code, goal=goal)

            try:
                result = self.graph.invoke(state)
                yield FileReviewResult(
                    filename=filename,
                    status=result["final_status"],
                    feedback_history=result["feedback_history"],
                    attempts=result["attempts_count"],
                    original_code=result["original_code"],
                    refactored_code=result.get("current_code") or code
                )

            except Exception as e:
                
                yield FileReviewResult(
                    filename=filename,
                    status="FAILED",
                    attempts=0,
                    feedback_history=[f"Error in {filename}: {e}"],
                    original_code=code,
                    refactored_code=code,
                )


    def format_markdown_report(self, results: Iterator[FileReviewResult]) -> str:
        results = list(results)

        if not results:
            return "## PR Refactoring Report\n\nNo valid Python files found to review."


        approved_count = sum(1 for r in results if r.status == "APPROVED")
        report_lines = [
            "# Automated PR Refactoring & Review Report",
            f"**Summary:** {approved_count}/{len(results)} files approved.\n",
        ]

        for result in results:
            report_lines.append(f"## File: `{result.filename}`")
            report_lines.append(f"- **Status:** {result.status}")
            report_lines.append(f"- **Attempts:** {result.attempts}")

            if result.status == "APPROVED":
                diff_lines = list(
                    difflib.unified_diff(
                        result.original_code.splitlines(),
                        result.refactored_code.splitlines(),
                        fromfile=f"a/{result.filename}",
                        tofile=f"b/{result.filename}",
                        lineterm="",
                    )
                )
                if diff_lines:
                    diff_text = "\n".join(diff_lines)
                    report_lines.append(f"\n### Suggested Refactoring Diff:\n```diff\n{diff_text}\n```")

            if result.feedback_history:
                report_lines.append("\n### Review & Guardrails Notes:")
                for feedback in result.feedback_history:
                    report_lines.append(f"- {feedback}")

            report_lines.append("\n---\n")

        return "\n".join(report_lines)