"""Phase 4 educational engine schemas: interruptions, assessments, and STT."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .contracts import CognitiveProfile

DiagnosticEvaluationTier = Literal["initial", "correct_advanced", "partial", "wrong", "unknown"]
InterruptionAction = Literal["ask", "simpler", "deeper", "variable", "derivation", "example"]
AssessmentFormat = Literal[
    "multiple_choice",
    "short_answer",
    "essay",
    "numerical_derivation",
    "application",
]


class InterruptContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_block_id: str = Field(min_length=1)
    target_label: str = Field(min_length=1)
    target_type: str = Field(min_length=1)
    excerpt: str = Field(default="", max_length=2000)
    action: InterruptionAction = "ask"


class AssessmentQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    subject: str = Field(min_length=1)
    topic: str = Field(min_length=1)
    format: AssessmentFormat
    prompt: str = Field(min_length=1)
    options: list[str] | None = None
    expected_unit: str | None = None
    max_length_chars: int = Field(ge=50, le=5000)
    rubric_hint: str = Field(min_length=1)


class AssessmentSubmissionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conversation_id: str = Field(min_length=1)
    question_id: str = Field(min_length=1)
    subject: str = Field(min_length=1)
    topic: str = Field(min_length=1)
    format: AssessmentFormat
    answer_text: str = Field(min_length=1, max_length=5000)
    input_type: Literal["text", "voice"] = "text"


class AssessmentEvaluationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assessment_id: str
    question_id: str
    score: float = Field(ge=0.0)
    max_score: float = Field(gt=0.0)
    passed: bool
    feedback: str
    identified_gaps: list[str] = Field(default_factory=list)
    updated_profile: CognitiveProfile


class SpeechToTextResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    transcript: str
    is_mock: bool
    provider_label: str
    duration_ms: int = Field(ge=0)
    note: str | None = None
