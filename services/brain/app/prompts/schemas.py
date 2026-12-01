"""Strict Pydantic output schemas for the 7 Brain system prompts (spec section 4.5)."""

from __future__ import annotations

from typing import Literal

from apollon_schemas import Citation, CognitiveProfile, DualChannelResponse, OrganType
from pydantic import BaseModel, ConfigDict, Field


class MasterBrainRouterOutput(BaseModel):
    """Output contract for Prompt #1: Master Brain Router."""

    model_config = ConfigDict(extra="forbid")

    subject: str = Field(min_length=1)
    topic: str = Field(min_length=1)
    complexity: Literal["low", "medium", "high", "research"]
    requires_research: bool
    requires_math_verification: bool
    requires_cpp_kernel: bool = False
    requires_visual_2d: bool
    requires_sim_3d: bool
    requires_manim: bool
    suggested_organs: list[OrganType] = Field(min_length=1)
    routing_rationale: str = Field(min_length=1)


class DiagnosticEvaluatorOutput(BaseModel):
    """Output contract for Prompt #2: Diagnostic Interview Evaluator."""

    model_config = ConfigDict(extra="forbid")

    evaluation_tier: Literal["initial", "correct_advanced", "partial", "wrong", "unknown"]
    identified_gaps: list[str] = Field(default_factory=list)
    mastered_signals: list[str] = Field(default_factory=list)
    difficulty_delta: Literal[-1, 0, 1]
    ready_for_lecture: bool
    next_question_text: str | None = None
    rationale: str = Field(min_length=1)


class ResearchEvaluationOutput(BaseModel):
    """Output contract for Prompt #4: Research and Source Evaluation Agent."""

    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1)
    citations: list[Citation] = Field(default_factory=list)
    key_findings: list[str] = Field(default_factory=list)
    uncertainties_or_outdated: list[str] = Field(default_factory=list)


class KnownVariable(BaseModel):
    model_config = ConfigDict(extra="forbid")

    symbol: str = Field(min_length=1)
    value: float
    unit: str = Field(min_length=1)


class MathVerificationExtraction(BaseModel):
    """Output contract for Prompt #5: Mathematical Verification Agent."""

    model_config = ConfigDict(extra="forbid")

    problem_kind: Literal[
        "orbital_hohmann",
        "escape_velocity",
        "projectile_motion",
        "ode_decay",
        "definite_integral",
        "linear_system",
        "none",
    ]
    known_variables: list[KnownVariable] = Field(default_factory=list)
    target_unknown: str = Field(min_length=1)
    target_unit: str = Field(min_length=1)
    llm_proposed_value: float | None = None
    llm_proposed_unit: str | None = None
    assumptions: list[str] = Field(default_factory=list)
    boundary_conditions: list[str] = Field(default_factory=list)


class AdjustableVariableSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    symbol: str = Field(min_length=1)
    unit: str = Field(min_length=1)
    default_value: float
    min_value: float
    max_value: float
    governing_equation: str = Field(min_length=1)


class VisualizationPlanOutput(BaseModel):
    """Output contract for Prompt #6: Visualization Planning Agent."""

    model_config = ConfigDict(extra="forbid")

    should_visualize: bool
    format: Literal["none", "diagram_2d", "simulation_3d", "manim_animation", "combined"]
    scientific_status: Literal[
        "physically_validated",
        "mathematically_derived",
        "conceptual_illustration",
        "explanatory_animation",
    ]
    adjustable_variables: list[AdjustableVariableSpec] = Field(default_factory=list)
    scene_summary: str = Field(min_length=1)


PROMPT_OUTPUT_MODELS: dict[str, type[BaseModel]] = {
    "01_master_brain_router": MasterBrainRouterOutput,
    "02_diagnostic_interview_evaluator": DiagnosticEvaluatorOutput,
    "03_student_cognitive_profile_generator": CognitiveProfile,
    "04_research_source_evaluator": ResearchEvaluationOutput,
    "05_math_verification_agent": MathVerificationExtraction,
    "06_visualization_planning_agent": VisualizationPlanOutput,
    "07_dual_channel_response_synthesizer": DualChannelResponse,
}
