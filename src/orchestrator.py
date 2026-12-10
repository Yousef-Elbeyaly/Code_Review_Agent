from typing import Callable, Literal
from langgraph.graph import StateGraph, START, END
from langgraph.graph.state import CompiledStateGraph
from schemas import WorkerFlowState, WorkerOutput, EvaluatorOutput
from guardrails import CodeAnalyzer


class BuildRefactoringGraph:
    def __init__(self, worker_fn: Callable[[WorkerFlowState], WorkerOutput], evaluator_fn: Callable[[WorkerFlowState], EvaluatorOutput]):
        self.worker_fn = worker_fn
        self.evaluator_fn = evaluator_fn

    def worker_node(self, state: WorkerFlowState) -> dict:
        
        result = self.worker_fn(state)
        new_attempts_count = state.attempts_count + 1
        return {"current_code": result.modified_code, "attempts_count": new_attempts_count}

    def guardrails_node(self, state: WorkerFlowState) -> dict:
        analyzer = CodeAnalyzer(state.current_code)
        is_valid, message = analyzer.analyze()
        issues = analyzer.check_security()

        if not is_valid or len(issues) > 0:
            update = {
                "passed_guardrails": False,
                "feedback_history": state.feedback_history + [f"Guardrails issues: {message}, Security issues: {issues}"],
            }
            if state.attempts_count >= state.max_retries:
                update["final_status"] = "FAILED"
            return update
        return {"passed_guardrails": True}
    
    def evaluator_node(self, state: WorkerFlowState) -> dict:
        eval_res = self.evaluator_fn(state)
        
        if eval_res.status == "PASS":
            return {"final_status": "APPROVED"}

        update = {"feedback_history": state.feedback_history + [eval_res.actionable_feedback]}

        if state.attempts_count >= state.max_retries:
            update["final_status"] = "FAILED"

        return update
        
    def route_after_guardrails(self, state: WorkerFlowState) -> Literal["EvaluatorNode", "WorkerNode", END]:

        if state.passed_guardrails:
            return "EvaluatorNode"
        
        if state.attempts_count >= state.max_retries:
            return END
        else:
            return "WorkerNode"


    def route_after_evaluator(self, state: WorkerFlowState) -> Literal["WorkerNode", END]:

        if state.final_status == "APPROVED":
            return END
        elif state.attempts_count >= state.max_retries:
            return END
        else:
            return "WorkerNode"
    


    def build_refactoring_graph(self) -> CompiledStateGraph:
        graph = StateGraph(WorkerFlowState)

        graph.add_node("WorkerNode", self.worker_node)
        graph.add_node("GuardrailsNode", self.guardrails_node)
        graph.add_node("EvaluatorNode", self.evaluator_node)

        graph.add_edge(START, "WorkerNode")
        graph.add_edge("WorkerNode", "GuardrailsNode")
        graph.add_conditional_edges("GuardrailsNode", self.route_after_guardrails)
        graph.add_conditional_edges("EvaluatorNode", self.route_after_evaluator)

        return graph.compile()