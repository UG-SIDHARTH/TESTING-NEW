import { LearningMode } from "@apollon/schemas";

export interface ModeDefinition {
  id: LearningMode;
  label: string;
  shortLabel: string;
  strategyLabel: string;
  summary: string;
  starterPrompt: string;
}

export const LEARNING_MODES: ModeDefinition[] = [
  {
    id: "masterclass",
    label: "Masterclass",
    shortLabel: "Masterclass",
    strategyLabel: "STUDY · Adaptive Diagnostic",
    summary:
      "Starts with 5–6 short open-ended diagnostic questions, builds your profile, and delivers a tailored lecture.",
    starterPrompt: "Teach me Hohmann transfer orbits and delta-v from my current level.",
  },
  {
    id: "quick",
    label: "Quick",
    shortLabel: "Quick",
    strategyLabel: "INSTANT · Direct Answer",
    summary:
      "Immediate, concise answer and step-by-step derivation without diagnostic questioning or animations.",
    starterPrompt: "Compute and derive the escape velocity formula at Earth's surface.",
  },
  {
    id: "theory",
    label: "Theory",
    shortLabel: "Theory",
    strategyLabel: "ASK · Non-Visual Concepts",
    summary:
      "Conceptual and theoretical depth for history, biology, pure math, and scientific frameworks without forced 3D.",
    starterPrompt: "Explain the conceptual difference between Lagrangian and Hamiltonian mechanics.",
  },
  {
    id: "direct",
    label: "Direct",
    shortLabel: "Direct",
    strategyLabel: "STUDY · No Diagnostic",
    summary:
      "Skips diagnostic questions and opens directly into full lecture depth matched to your stated background.",
    starterPrompt: "I know multivariable calculus. Teach me Navier-Stokes momentum conservation.",
  },
];

export function getModeDefinition(mode: LearningMode): ModeDefinition {
  return LEARNING_MODES.find((item) => item.id === mode) ?? LEARNING_MODES[0];
}
