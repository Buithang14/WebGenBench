export interface MasterDatasetRow {
  run_id: string;
  experiment_name: string;
  ide_name: string;
  ide_label: string;
  agent_name: string;
  model_name: string;
  ide_version: string;
  task_id: string;
  task_name: string;
  prompt_condition: string;
  repetition_num: number;
  blind_code: string;
  status: string;
  duration_seconds: number;
  total_loc: number;
  file_count: number;
  html_validity_score: number;
  accessibility_score: number;
  responsive_score: number;
  design_similarity_score: number;
  code_quality_score: number;
  runtime_cleanliness_score: number;
  weighted_total_score: number;
  start_time: string;
}

export interface AnalyticsReportResponse {
  experiment_id: string;
  success_run_count: number;
  table1_ide_comparison: Array<Record<string, unknown>>;
  table2_condition_comparison: Array<Record<string, unknown>>;
  table3_task_breakdown: Array<Record<string, unknown>>;
  table4_human_ratings: Array<Record<string, unknown>>;
  table4_inter_rater_agreement: Array<Record<string, unknown>>;
  agreement_summary: {
    status: string;
    message: string;
    total_ratings: number;
    total_raters: number;
    multi_rated_samples_count: number;
    exact_agreement_pct: number;
    within_one_point_pct: number;
    mean_score_difference: number;
    inter_rater_std: number;
    overall_icc: number | null;
    overall_weighted_kappa: number | null;
    overall_krippendorff_alpha: number | null;
    agreement_level: string;
  };
  master_dataset: MasterDatasetRow[];
}
