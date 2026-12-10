from pydantic import BaseModel, Field, field_validator
from typing import Optional, Literal

class WorkerFlowState(BaseModel):
    original_code: str = Field(..., description="The original code snippet that needs to be refactored or improved.")
    goal: str = Field(..., description="The goal of the refactoring or improvement.")
    current_code: Optional[str] = None
    attempts_count: int = 0
    max_retries: int = 3
    passed_guardrails: bool = False
    feedback_history: list[str] = Field(default_factory=list, description="A history of feedback received during the refactoring process.")
    final_status: Literal["IN_PROGRESS", "APPROVED", "FAILED"] = "IN_PROGRESS"

    @field_validator("original_code", "goal")
    @classmethod
    def must_not_be_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Field cannot be empty or whitespace only.")
        return v
    
class WorkerOutput(BaseModel):
    modified_code: str = Field(..., description="The refactored or improved code snippet.")
    changes_summary: list[str] = Field(..., description="A summary of the changes made.")
    assumptions: list[str] = Field(..., description="The assumptions made during the refactoring process.")

class CodeIssue(BaseModel):
    category: Literal["SECURITY", "LOGIC", "PERFORMANCE", "STYLE"] = Field(..., description="The category of the code issue.")
    description: str = Field(..., description="A description of the code issue.")
    suggested_fix: str = Field(..., description="The suggested fix for the code issue.")

class EvaluatorOutput(BaseModel):
    status: Literal["PASS", "FAIL"] = Field(..., description="The evaluation status.")
    issues: list[CodeIssue] = Field(..., description="The list of code issues found.")
    actionable_feedback: str = Field(..., description="Feedback that can be acted upon to improve the code.")


class FileReviewResult(BaseModel):
    filename: str
    status: Literal["APPROVED", "FAILED"]
    attempts: int
    original_code: str
    refactored_code: str
    feedback_history: list[str] = Field(default_factory=list)