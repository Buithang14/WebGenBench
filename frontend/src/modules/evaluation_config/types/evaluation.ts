import type { ScoringWeights } from "../../../types/api";

export interface BlindSampleItem {
  blind_code: string;
  task_id: string;
  status: string;
  has_project: boolean;
}

export interface BlindSampleDetail {
  blind_code: string;
  task_id: string;
  reference_image_url: string | null;
  screenshots: Array<{
    viewport_width: number;
    image_url: string;
    exists: boolean;
  }>;
  human_ratings: Array<{
    rater_id: string;
    blind_code: string;
    layout_score: number;
    aesthetics_score: number;
    readability_score: number;
    completeness_score: number;
    average_rating: number;
    comment: string | null;
    rated_at: string | null;
  }>;
}

export interface AgreementResponse {
  agreement: {
    status: string;
    message?: string;
    exact_agreement_pct?: number;
    within_one_point_pct?: number;
    mean_score_difference?: number;
    overall_icc?: number | null;
    overall_weighted_kappa?: number | null;
    overall_krippendorff_alpha?: number | null;
    kappa_reliability_estimate?: number;
    agreement_level?: string;
  };
  consensus: Array<{
    blind_code: string;
    rater_count: number;
    overall_avg: number;
    overall_std: number;
    layout_stats: { mean: number; std: number };
    aesthetics_stats: { mean: number; std: number };
    readability_stats: { mean: number; std: number };
    completeness_stats: { mean: number; std: number };
  }>;
}

export interface WeightsSnapshotResponse {
  weights: ScoringWeights;
  runs: Array<{
    run_id: string;
    ide_name: string;
    task_id: string;
    current_total: number;
    raw_scores: ScoringWeights;
  }>;
}
