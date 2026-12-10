from orchestrator import BuildRefactoringGraph, EvaluatorOutput, WorkerOutput, WorkerFlowState

def test_build_refactoring_graph_success():
    def dummy_worker_fn(state: WorkerFlowState) -> WorkerOutput:
        return WorkerOutput(modified_code="x = 1", changes_summary=[], assumptions=[])

    def dummy_evaluator_fn(state: WorkerFlowState) -> EvaluatorOutput:
        return EvaluatorOutput(status="PASS", actionable_feedback="Good job!", issues=[])

    graph_builder = BuildRefactoringGraph(worker_fn=dummy_worker_fn, evaluator_fn=dummy_evaluator_fn)
    graph = graph_builder.build_refactoring_graph()

    initial_state = WorkerFlowState(
        original_code="def add(a,b): return a+b",
        goal="Add type hints"
        )
    
    result = graph.invoke(initial_state)
    assert result["attempts_count"] == 1
    assert result["final_status"] == "APPROVED"
    assert graph is not None
    assert "WorkerNode" in graph.nodes
    assert "GuardrailsNode" in graph.nodes
    assert "EvaluatorNode" in graph.nodes

def test_build_refactoring_graph_fail():
    def dummy_worker_fn(state: WorkerFlowState) -> WorkerOutput:
        return WorkerOutput(modified_code="x = 1", changes_summary=[], assumptions=[])

    def dummy_evaluator_fn(state: WorkerFlowState) -> EvaluatorOutput:
        return EvaluatorOutput(status="FAIL", actionable_feedback="Try again!", issues=[])

    graph_builder = BuildRefactoringGraph(worker_fn=dummy_worker_fn, evaluator_fn=dummy_evaluator_fn)
    graph = graph_builder.build_refactoring_graph()

    initial_state = WorkerFlowState(
    original_code="def add(a,b): return a+b",
    goal="Add type hints"
    )

    result = graph.invoke(initial_state)

    assert result["current_code"] == "x = 1"
    assert result["final_status"] == "FAILED"
    assert "Try again!" in result["feedback_history"]
    assert len(result["feedback_history"]) == 3

def test_build_refactoring_graph_guardrails_fail():
    def dummy_worker_fn(state: WorkerFlowState) -> WorkerOutput:
        if state.attempts_count == 0:
            return WorkerOutput(modified_code="x ;= 1", changes_summary=[], assumptions=[])
        return WorkerOutput(modified_code="x = 1", changes_summary=[], assumptions=[])

    def dummy_evaluator_fn(state: WorkerFlowState) -> EvaluatorOutput:
        return EvaluatorOutput(status="PASS", actionable_feedback="Good job!", issues=[])

    graph_builder = BuildRefactoringGraph(worker_fn=dummy_worker_fn, evaluator_fn=dummy_evaluator_fn)
    graph = graph_builder.build_refactoring_graph()

    initial_state = WorkerFlowState(
        original_code="def add(a,b): return a+b",
        goal="Add type hints"
    )

    result = graph.invoke(initial_state)

    assert result["passed_guardrails"] is True
    assert "Guardrails issues" in result["feedback_history"][0]
    assert result["attempts_count"] == 2

    