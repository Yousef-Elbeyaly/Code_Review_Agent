from orchestrator import BuildRefactoringGraph
from pr_runner import PRBatchRunner
from schemas import CodeIssue, EvaluatorOutput, WorkerFlowState, WorkerOutput


def dummy_worker(state: WorkerFlowState) -> WorkerOutput:
    # Simulate file3 producing forbidden code that fails AST guardrails
    if "file_3" in state.original_code:
        return WorkerOutput(
            modified_code="import os\nx = 3",
            changes_summary=["Added os import"],
            assumptions=[],
        )
    return WorkerOutput(
        modified_code=f"# refactored\n{state.original_code}",
        changes_summary=["Added header comment"],
        assumptions=[],
    )


def dummy_evaluator(state: WorkerFlowState) -> EvaluatorOutput:
    return EvaluatorOutput(
        status="PASS",
        issues=[],
        actionable_feedback="",
    )


def test_batch_runner_processes_all_five_files():
    graph = BuildRefactoringGraph(
        worker_fn=dummy_worker,
        evaluator_fn=dummy_evaluator,
    ).build_refactoring_graph()

    runner = PRBatchRunner(graph=graph)

    files = {
        "file1.py": "x = 1",
        "file2.py": "x = 2",
        "file3.py": "# file_3\nx = 3",
        "file4.py": "x = 4",
        "file5.py": "x = 5",
    }

    results = list(runner.process_files(files, goal="Refactor code"))
    report = runner.format_markdown_report(results)

    assert len(results) == 5
    statuses = {r.filename: r.status for r in results}
    assert statuses["file1.py"] == "APPROVED"
    assert statuses["file2.py"] == "APPROVED"
    assert statuses["file3.py"] == "FAILED"
    assert statuses["file4.py"] == "APPROVED"
    assert statuses["file5.py"] == "APPROVED"

    for fname in files:
        assert fname in report
    assert "```diff" in report