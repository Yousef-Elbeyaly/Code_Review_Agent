from functools import lru_cache
from config import get_settings
from openai import OpenAI
from schemas import WorkerFlowState, WorkerOutput, EvaluatorOutput

settings = get_settings()

WORKER_SYSTEM_PROMPT = """You are a senior Python software engineer specializing in clean, maintainable code refactoring.
        Your task is to refactor or upgrade the provided Python code strictly according to the user's goal.

        Rules:
        1. Preserve the original behavior and logic unless the goal explicitly asks to change it.
        2. If previous feedback is provided, you MUST fix every issue mentioned.
        3. Write clean, idiomatic, and safe Python code (avoid dangerous calls like eval, exec, or unnecessary system imports).
        4. The `modified_code` field MUST contain ONLY raw, valid Python code with NO markdown fences (do NOT wrap it in ```python or ```).
        5. Fill `changes_summary` with concise bullet-style descriptions of what you changed, and `assumptions` with any assumptions you made."""

EVALUATOR_SYSTEM_PROMPT = """You are a strict, objective senior Python code reviewer.
        Your task is to evaluate whether the refactored code successfully achieves the stated goal compared to the original code.

        Evaluation Criteria:
        1. Goal Completion: Does the refactored code fully satisfy the requested goal?
        2. Correctness: Does it preserve the original logic without introducing bugs or regressions?
        3. Code Quality: Is the code clean, readable, and idiomatic Python?

        Rules:
        - Return status "PASS" ONLY if all criteria are met with no remaining issues.
        - Return status "FAIL" if anything is missing, broken, or violates the goal.
        - When returning "FAIL", list each specific problem in `issues` and write clear, concrete instructions on how to fix them in `actionable_feedback`."""


@lru_cache
def get_client():
    return OpenAI(
    base_url=settings.base_url,
    api_key=settings.api_key,
    timeout=30.0
    )

def get_model_response(client, model, system_prompt, user_prompt, response_format):
    response = client.beta.chat.completions.parse(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.0,
        response_format=response_format,
        max_tokens=8192
    )
    return response.choices[0].message.parsed

def build_worker_user_prompt(state: WorkerFlowState) -> str:
    code_to_refactor = state.current_code or state.original_code
    feedback_section = ""

    if state.feedback_history:
        formatted_feedback = "\n".join(f"- {item}" for item in state.feedback_history)
        feedback_section = f"\n\nPrevious Feedback (YOU MUST FIX THESE ISSUES):\n{formatted_feedback}"

    return (
        f"Goal:\n{state.goal}\n\n"
        f"Code:\n{code_to_refactor}"
        f"{feedback_section}"
    )

def build_evaluator_user_prompt(state: WorkerFlowState) -> str:
    return (
        f"Goal:\n{state.goal}\n\n"
        f"Original Code:\n{state.original_code}\n\n"
        f"Refactored Code:\n{state.current_code}"
    )

def worker_agent(state: WorkerFlowState) -> WorkerOutput:
    client = get_client()

    user_prompt = build_worker_user_prompt(state)

    return get_model_response(client=client, model=settings.chat_model, user_prompt=user_prompt, system_prompt=WORKER_SYSTEM_PROMPT, response_format=WorkerOutput)

def evaluator_agent(state: WorkerFlowState) -> EvaluatorOutput:
    client = get_client()


    user_prompt = build_evaluator_user_prompt(state)

    return get_model_response(client=client, model=settings.chat_model, user_prompt=user_prompt, system_prompt=EVALUATOR_SYSTEM_PROMPT, response_format=EvaluatorOutput)