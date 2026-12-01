"""Canonical Pydantic v2 contracts for APOLLON."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

LearningMode = Literal["masterclass", "quick", "theory", "direct"]
BackendStrategy = Literal["STUDY", "INSTANT", "ASK"]

MODE_STRATEGY_MAP: dict[LearningMode, BackendStrategy] = {
    "masterclass": "STUDY",
    "quick": "INSTANT",
    "theory": "ASK",
    "direct": "STUDY",
}

_DISALLOWED_VOICE_PATTERNS = [
    re.compile(r"\$\$[\s\S]*\$\$"),
    re.compile(r"\\\[|\\\]"),
    re.compile(r"\\(?:frac|int|sum|prod|sqrt|partial|nabla)\b"),
    re.compile(r"```"),
    re.compile(r"\|[-:]{2,}\|"),
]


class VoiceSegment(BaseModel):
    """Synchronized spoken segment anchored to a visual workspace block."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    text: str = Field(min_length=1)
    target_block_id: str | None = None


class VoiceScript(BaseModel):
    """Spoken-English-only narration channel."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1)
    segments: list[VoiceSegment] = Field(default_factory=list)
    estimated_duration_sec: float = Field(ge=0.0)

    @field_validator("text")
    @classmethod
    def validate_spoken_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("voice_script.text must not be blank")
        for pattern in _DISALLOWED_VOICE_PATTERNS:
            if pattern.search(stripped):
                raise ValueError(
                    f"voice_script.text contains raw markup forbidden in spoken text: {pattern.pattern}"
                )
        return stripped


WorkspaceBlockType = Literal[
    "heading",
    "markdown",
    "equation",
    "derivation_step",
    "calculation_result",
    "diagram_2d",
    "simulation_3d",
    "animation_manim",
    "table",
    "assessment_prompt",
    "further_reading",
]


class WorkspaceBlock(BaseModel):
    """Structured content block inside visual_workspace."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    type: WorkspaceBlockType
    section_index: int | None = Field(default=None, ge=1, le=16)
    interruptible_label: str | None = None
    content: dict[str, Any] = Field(default_factory=dict)


class Citation(BaseModel):
    """Authoritative research source citation."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    url: str = Field(min_length=1)
    source_name: str = Field(min_length=1)
    source_tier: Literal["primary_institution", "peer_reviewed", "official_docs", "general_web"]
    claim_status: Literal["established", "experimental", "theoretical", "hypothesis"]
    published_date: str | None = None
    verified: bool


class DiagnosticStateSummary(BaseModel):
    """Diagnostic progress attached to visual_workspace."""

    model_config = ConfigDict(extra="forbid")

    active: bool
    question_index: int = Field(ge=0)
    max_questions: int = Field(ge=1, le=10)
    question_type: Literal["open_ended"] = "open_ended"
    status: Literal["not_started", "in_progress", "completed", "skipped"]


class VisualWorkspace(BaseModel):
    """Structured UI rendering channel."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = None
    blocks: list[WorkspaceBlock] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    diagnostic_state: DiagnosticStateSummary | None = None


class DualChannelMetadata(BaseModel):
    """Provenance, verification, and fallback telemetry for an AI response."""

    model_config = ConfigDict(extra="forbid")

    organs_used: list[str] = Field(default_factory=list)
    verification_status: Literal[
        "scipy_verified", "cpp_verified", "analytical", "conceptual", "partial"
    ]
    disagreement_reconciled: bool = False
    reconciliation_notes: list[str] = Field(default_factory=list)
    degraded_components: list[str] = Field(default_factory=list)
    mocked_providers: list[str] = Field(default_factory=list)
    cached: bool = False
    latency_ms: int = Field(ge=0)


class DualChannelResponse(BaseModel):
    """Typed dual-channel envelope required for every AI response."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0.0"] = "1.0.0"
    response_id: str = Field(min_length=1)
    conversation_id: str = Field(min_length=1)
    message_id: str = Field(min_length=1)
    mode: LearningMode
    strategy: BackendStrategy
    voice_script: VoiceScript
    visual_workspace: VisualWorkspace
    metadata: DualChannelMetadata


KnowledgeLevel = Literal[
    "foundational",
    "developing",
    "intermediate",
    "university",
    "advanced_research",
]
MathReadinessLevel = Literal["unknown", "basic", "proficient", "advanced"]


class KnowledgeGap(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic: str = Field(min_length=1)
    description: str = Field(min_length=1)
    severity: Literal["low", "medium", "high"]
    detected_at: str


class MathematicalReadiness(BaseModel):
    model_config = ConfigDict(extra="forbid")

    algebra: MathReadinessLevel = "unknown"
    calculus: MathReadinessLevel = "unknown"
    linear_algebra: MathReadinessLevel = "unknown"
    differential_equations: MathReadinessLevel = "unknown"
    vector_calculus: MathReadinessLevel = "unknown"
    numerical_methods: MathReadinessLevel = "unknown"


class CompletedLessonRef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conversation_id: str
    topic: str
    completed_at: str


class AssessmentResultRef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assessment_id: str
    topic: str
    format: str
    score: float = Field(ge=0.0)
    max_score: float = Field(gt=0.0)
    completed_at: str


class LearningModePreferences(BaseModel):
    model_config = ConfigDict(extra="forbid")

    default_mode: LearningMode = "masterclass"
    visuals_enabled: bool = True
    tts_enabled: bool = False


class CognitiveProfile(BaseModel):
    """Subject-isolated cognitive profile for a student."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0.0"] = "1.0.0"
    profile_id: str = Field(min_length=1)
    user_id: str = Field(min_length=1)
    subject: str = Field(min_length=1)
    current_knowledge_level: KnowledgeLevel = "foundational"
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    mastered_concepts: list[str] = Field(default_factory=list)
    missing_prerequisites: list[str] = Field(default_factory=list)
    exact_knowledge_gaps: list[KnowledgeGap] = Field(default_factory=list)
    mathematical_readiness: MathematicalReadiness = Field(default_factory=MathematicalReadiness)
    previously_completed_lessons: list[CompletedLessonRef] = Field(default_factory=list)
    assessment_results: list[AssessmentResultRef] = Field(default_factory=list)
    preferred_explanation_depth: Literal[
        "intuitive", "balanced", "rigorous", "research"
    ] = "balanced"
    learning_mode_preferences: LearningModePreferences = Field(
        default_factory=LearningModePreferences
    )
    updated_at: str


OrganType = Literal[
    "ollama", "gpt_oss", "perplexity", "gemini", "scipy", "cpp", "manim", "threejs"
]


class OrchestrationTask(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str = Field(min_length=1)
    organ: OrganType
    prompt_id: str
    depends_on: list[str] = Field(default_factory=list)
    concurrency_group: Literal["llm", "compute", "render", "io"]
    timeout_ms: int = Field(ge=100)
    max_retries: int = Field(ge=0, le=5)
    required: bool = True
    payload: dict[str, Any] = Field(default_factory=dict)


class OrchestrationPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    plan_id: str = Field(min_length=1)
    request_id: str = Field(min_length=1)
    conversation_id: str = Field(min_length=1)
    user_id: str = Field(min_length=1)
    mode: LearningMode
    strategy: BackendStrategy
    subject: str = Field(min_length=1)
    complexity: Literal["low", "medium", "high", "research"]
    requires_research: bool
    requires_math_verification: bool
    requires_visual_2d: bool
    requires_sim_3d: bool
    requires_manim: bool
    tasks: list[OrchestrationTask] = Field(default_factory=list)


class HealthDatabaseStatus(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dialect: str
    connected: bool
    tables_count: int = Field(ge=0)


class HealthRoundtripResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ok", "degraded", "error"]
    service: str
    environment: str
    database: HealthDatabaseStatus
    alembic_revision: str | None
    schema_contract_version: str = "1.0.0"
    timestamp_utc: str
    roundtrip_echo: str
    checks: dict[str, bool]
