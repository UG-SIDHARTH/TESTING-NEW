import type { LearningMode } from "./dualChannel.ts";

export type KnowledgeLevel =
  | "foundational"
  | "developing"
  | "intermediate"
  | "university"
  | "advanced_research";

export type MathReadinessLevel = "unknown" | "basic" | "proficient" | "advanced";

export interface KnowledgeGap {
  topic: string;
  description: string;
  severity: "low" | "medium" | "high";
  detected_at: string;
}

export interface CompletedLessonRef {
  conversation_id: string;
  topic: string;
  completed_at: string;
}

export interface AssessmentResultRef {
  assessment_id: string;
  topic: string;
  format: string;
  score: number;
  max_score: number;
  completed_at: string;
}

export interface CognitiveProfile {
  schema_version: "1.0.0";
  profile_id: string;
  user_id: string;
  subject: string;
  current_knowledge_level: KnowledgeLevel;
  confidence_score: number;
  mastered_concepts: string[];
  missing_prerequisites: string[];
  exact_knowledge_gaps: KnowledgeGap[];
  mathematical_readiness: {
    algebra: MathReadinessLevel;
    calculus: MathReadinessLevel;
    linear_algebra: MathReadinessLevel;
    differential_equations: MathReadinessLevel;
    vector_calculus: MathReadinessLevel;
    numerical_methods: MathReadinessLevel;
  };
  previously_completed_lessons: CompletedLessonRef[];
  assessment_results: AssessmentResultRef[];
  preferred_explanation_depth: "intuitive" | "balanced" | "rigorous" | "research";
  learning_mode_preferences: {
    default_mode: LearningMode;
    visuals_enabled: boolean;
    tts_enabled: boolean;
  };
  updated_at: string;
}
