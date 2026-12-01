import type { CognitiveProfile } from "./cognitiveProfile.ts";

export type DiagnosticEvaluationTier =
  | "initial"
  | "correct_advanced"
  | "partial"
  | "wrong"
  | "unknown";

export type InterruptionAction =
  | "ask"
  | "simpler"
  | "deeper"
  | "variable"
  | "derivation"
  | "example";

export interface InterruptContext {
  target_block_id: string;
  target_label: string;
  target_type: string;
  excerpt: string;
  action: InterruptionAction;
}

export type AssessmentFormat =
  | "multiple_choice"
  | "short_answer"
  | "essay"
  | "numerical_derivation"
  | "application";

export interface AssessmentQuestion {
  id: string;
  subject: string;
  topic: string;
  format: AssessmentFormat;
  prompt: string;
  options?: string[] | null;
  expected_unit?: string | null;
  max_length_chars: number;
  rubric_hint: string;
}

export interface AssessmentSubmissionRequest {
  conversation_id: string;
  question_id: string;
  subject: string;
  topic: string;
  format: AssessmentFormat;
  answer_text: string;
  input_type: "text" | "voice";
}

export interface AssessmentEvaluationResult {
  assessment_id: string;
  question_id: string;
  score: number;
  max_score: number;
  passed: boolean;
  feedback: string;
  identified_gaps: string[];
  updated_profile: CognitiveProfile;
}

export interface SpeechToTextResponse {
  transcript: string;
  is_mock: boolean;
  provider_label: string;
  duration_ms: number;
  note?: string | null;
}
