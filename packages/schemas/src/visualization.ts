export type ScientificStatus =
  | "physically_validated"
  | "mathematically_derived"
  | "conceptual_illustration"
  | "explanatory_animation";

export type SimulationType = "projectile_motion" | "two_body_orbit" | "vector_field";

export interface Diagram2DAnnotation {
  id: string;
  label: string;
  x: number;
  y: number;
  symbol: string;
  unit?: string | null;
  description: string;
}

export interface Diagram2DElement {
  kind: "line" | "arrow" | "circle" | "curve" | "grid";
  points?: number[][] | null;
  x?: number | null;
  y?: number | null;
  r?: number | null;
  color?: string | null;
  label?: string | null;
  stroke_width?: number;
}

export interface Diagram2DSpec {
  diagram_id: string;
  title: string;
  subtitle: string;
  x_label: string;
  y_label: string;
  view_box: [number, number, number, number];
  elements: Diagram2DElement[];
  annotations: Diagram2DAnnotation[];
}

export interface SimParameterSpec {
  key: string;
  label: string;
  symbol: string;
  unit: string;
  min_val: number;
  max_val: number;
  step: number;
  value: number;
  governing_equation: string;
}

export interface SimObjectSpec {
  id: string;
  name: string;
  kind: "sphere" | "arrow" | "trajectory" | "marker";
  color: string;
  position: [number, number, number];
  radius?: number | null;
  properties: Record<string, string>;
}

export interface Simulation3DSpec {
  sim_id: string;
  sim_type: SimulationType;
  title: string;
  scientific_status: ScientificStatus;
  governing_equation: string;
  explanation: string;
  duration_sec: number;
  parameters: SimParameterSpec[];
  objects: SimObjectSpec[];
  computed_metrics: Record<string, number | string>;
  trajectory_points: number[][][];
  field_vectors?: number[][] | null;
  verification_method: string;
}

export interface ManimAssetSpec {
  asset_id: string;
  title: string;
  status: "ready" | "degraded" | "failed";
  video_url?: string | null;
  mime_type?: string | null;
  engine_used: string;
  note?: string | null;
}

export interface SimulationPipelineRequest {
  sim_type: SimulationType;
  params: Record<string, number>;
  render_manim?: boolean;
}

export interface SimulationPipelineResponse {
  sim_3d: Simulation3DSpec;
  diagram_2d: Diagram2DSpec;
  manim_asset?: ManimAssetSpec | null;
}
