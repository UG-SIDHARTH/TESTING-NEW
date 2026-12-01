import type { BackendStrategy, LearningMode } from "./dualChannel.ts";

export type OrganType =
  | "ollama"
  | "gpt_oss"
  | "perplexity"
  | "gemini"
  | "scipy"
  | "cpp"
  | "manim"
  | "threejs";

export type ConcurrencyGroup = "llm" | "compute" | "render" | "io";

export interface OrchestrationTask {
  task_id: string;
  organ: OrganType;
  prompt_id: string;
  depends_on: string[];
  concurrency_group: ConcurrencyGroup;
  timeout_ms: number;
  max_retries: number;
  required: boolean;
  payload: Record<string, unknown>;
}

export interface OrchestrationPlan {
  plan_id: string;
  request_id: string;
  conversation_id: string;
  user_id: string;
  mode: LearningMode;
  strategy: BackendStrategy;
  subject: string;
  complexity: "low" | "medium" | "high" | "research";
  requires_research: boolean;
  requires_math_verification: boolean;
  requires_visual_2d: boolean;
  requires_sim_3d: boolean;
  requires_manim: boolean;
  tasks: OrchestrationTask[];
}
