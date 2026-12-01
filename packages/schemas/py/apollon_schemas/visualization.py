"""Phase 5 visualization contracts: 2D diagrams, Three.js 3D scenes, and Manim assets."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ScientificStatus = Literal[
    "physically_validated",
    "mathematically_derived",
    "conceptual_illustration",
    "explanatory_animation",
]
SimulationType = Literal["projectile_motion", "two_body_orbit", "vector_field"]


class Diagram2DAnnotation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    label: str = Field(min_length=1)
    x: float
    y: float
    symbol: str = Field(min_length=1)
    unit: str | None = None
    description: str = Field(min_length=1)


class Diagram2DElement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["line", "arrow", "circle", "curve", "grid"]
    points: list[list[float]] | None = None
    x: float | None = None
    y: float | None = None
    r: float | None = None
    color: str | None = None
    label: str | None = None
    stroke_width: float = 2.0


class Diagram2DSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    diagram_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    subtitle: str = Field(min_length=1)
    x_label: str = Field(min_length=1)
    y_label: str = Field(min_length=1)
    view_box: tuple[float, float, float, float]
    elements: list[Diagram2DElement] = Field(default_factory=list)
    annotations: list[Diagram2DAnnotation] = Field(default_factory=list)


class SimParameterSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str = Field(min_length=1)
    label: str = Field(min_length=1)
    symbol: str = Field(min_length=1)
    unit: str = Field(min_length=1)
    min_val: float
    max_val: float
    step: float = Field(gt=0.0)
    value: float
    governing_equation: str = Field(min_length=1)


class SimObjectSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    kind: Literal["sphere", "arrow", "trajectory", "marker"]
    color: str = Field(min_length=1)
    position: tuple[float, float, float]
    radius: float | None = None
    properties: dict[str, str] = Field(default_factory=dict)


class Simulation3DSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sim_id: str = Field(min_length=1)
    sim_type: SimulationType
    title: str = Field(min_length=1)
    scientific_status: ScientificStatus
    governing_equation: str = Field(min_length=1)
    explanation: str = Field(min_length=1)
    duration_sec: float = Field(gt=0.0)
    parameters: list[SimParameterSpec] = Field(default_factory=list)
    objects: list[SimObjectSpec] = Field(default_factory=list)
    computed_metrics: dict[str, float | str] = Field(default_factory=dict)
    trajectory_points: list[list[list[float]]] = Field(default_factory=list)
    field_vectors: list[list[float]] | None = None
    verification_method: str = Field(min_length=1)


class ManimAssetSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    asset_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    status: Literal["ready", "degraded", "failed"]
    video_url: str | None = None
    mime_type: str | None = None
    engine_used: str = Field(min_length=1)
    note: str | None = None


class SimulationPipelineRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sim_type: SimulationType
    params: dict[str, float] = Field(default_factory=dict)
    render_manim: bool = False


class SimulationPipelineResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sim_3d: Simulation3DSpec
    diagram_2d: Diagram2DSpec
    manim_asset: ManimAssetSpec | None = None
