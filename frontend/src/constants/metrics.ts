import type { ScoringWeights } from "../types/api";

export interface ScoringMetricMeta {
  key: keyof ScoringWeights;
  label: string;
  weight: number;
  weightHint: string;
}

export const SCORING_METRIC_META: readonly ScoringMetricMeta[] = [
  { key: "html_validity", label: "1. HTML Validity", weight: 0.15, weightHint: "mặc định 15%" },
  { key: "accessibility", label: "2. Accessibility (a11y)", weight: 0.2, weightHint: "mặc định 20%" },
  { key: "responsive", label: "3. Responsive Design", weight: 0.2, weightHint: "mặc định 20%" },
  { key: "design_similarity", label: "4. Design Similarity", weight: 0.25, weightHint: "mặc định 25%" },
  { key: "code_quality", label: "5. Code Quality", weight: 0.1, weightHint: "mặc định 10%" },
  { key: "runtime_cleanliness", label: "6. Runtime Cleanliness", weight: 0.1, weightHint: "mặc định 10%" },
];

export const SCORE_LEVEL_EXCELLENT = 85;
export const SCORE_LEVEL_GOOD = 70;
export const LIKERT_SCORE_LEVELS: readonly number[] = [1, 2, 3, 4, 5];
export const VIEWPORT_WIDTHS: readonly number[] = [1440, 768, 375];
