export type LearningMode = "masterclass" | "quick" | "theory" | "direct";
export type BackendStrategy = "STUDY" | "INSTANT" | "ASK";

export const MODE_STRATEGY_MAP: Record<LearningMode, BackendStrategy> = {
  masterclass: "STUDY",
  quick: "INSTANT",
  theory: "ASK",
  direct: "STUDY",
};

export interface VoiceSegment {
  id: string;
  text: string;
  target_block_id?: string | null;
}

export interface VoiceScript {
  text: string;
  segments: VoiceSegment[];
  estimated_duration_sec: number;
}

export type WorkspaceBlockType =
  | "heading"
  | "markdown"
  | "equation"
  | "derivation_step"
  | "calculation_result"
  | "diagram_2d"
  | "simulation_3d"
  | "animation_manim"
  | "table"
  | "assessment_prompt"
  | "further_reading";

export interface WorkspaceBlock {
  id: string;
  type: WorkspaceBlockType;
  section_index?: number | null;
  interruptible_label?: string | null;
  content: Record<string, unknown>;
}

export interface Citation {
  id: string;
  title: string;
  url: string;
  source_name: string;
  source_tier: "primary_institution" | "peer_reviewed" | "official_docs" | "general_web";
  claim_status: "established" | "experimental" | "theoretical" | "hypothesis";
  published_date?: string | null;
  verified: boolean;
}

export interface DiagnosticStateSummary {
  active: boolean;
  question_index: number;
  max_questions: number;
  question_type: "open_ended";
  status: "not_started" | "in_progress" | "completed" | "skipped";
}

export interface VisualWorkspace {
  title?: string | null;
  blocks: WorkspaceBlock[];
  citations: Citation[];
  diagnostic_state?: DiagnosticStateSummary | null;
}

export interface DualChannelMetadata {
  organs_used: string[];
  verification_status: "scipy_verified" | "cpp_verified" | "analytical" | "conceptual" | "partial";
  disagreement_reconciled: boolean;
  reconciliation_notes: string[];
  degraded_components: string[];
  mocked_providers: string[];
  cached: boolean;
  latency_ms: number;
}

export interface DualChannelResponse {
  schema_version: "1.0.0";
  response_id: string;
  conversation_id: string;
  message_id: string;
  mode: LearningMode;
  strategy: BackendStrategy;
  voice_script: VoiceScript;
  visual_workspace: VisualWorkspace;
  metadata: DualChannelMetadata;
}

const DISALLOWED_VOICE_PATTERNS: RegExp[] = [
  /\$\$[\s\S]*\$\$/,
  /\\\[|\\\]/,
  /\\(?:frac|int|sum|prod|sqrt|partial|nabla)\b/,
  /```/,
  /\|[-:]{2,}\|/,
];

/**
 * Validates that a dual-channel response contains clean spoken English in
 * `voice_script` and structurally valid `visual_workspace` blocks.
 */
export function validateDualChannelResponse(
  payload: unknown
): { ok: true; data: DualChannelResponse } | { ok: false; errors: string[] } {
  const errors: string[] = [];
  if (!payload || typeof payload !== "object") {
    return { ok: false, errors: ["Payload must be a JSON object"] };
  }
  const obj = payload as Record<string, unknown>;
  if (obj.schema_version !== "1.0.0") {
    errors.push("schema_version must equal '1.0.0'");
  }
  const voice = obj.voice_script as Record<string, unknown> | undefined;
  if (!voice || typeof voice.text !== "string" || voice.text.trim().length === 0) {
    errors.push("voice_script.text must be a non-empty string");
  } else {
    for (const pattern of DISALLOWED_VOICE_PATTERNS) {
      if (pattern.test(voice.text)) {
        errors.push(`voice_script.text contains raw markup matching ${pattern}`);
      }
    }
  }
  const visual = obj.visual_workspace as Record<string, unknown> | undefined;
  if (!visual || !Array.isArray(visual.blocks) || !Array.isArray(visual.citations)) {
    errors.push("visual_workspace must contain blocks and citations arrays");
  }
  if (errors.length > 0) {
    return { ok: false, errors };
  }
  return { ok: true, data: payload as DualChannelResponse };
}
