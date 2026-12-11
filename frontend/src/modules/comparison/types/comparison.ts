export interface RunDetailResponse {
  run: {
    id: string;
    experiment_id: number | null;
    ide_name: string;
    agent_name: string | null;
    model_name: string | null;
    ide_version: string | null;
    task_id: string;
    prompt_condition: string;
    repetition_num: number | null;
    prompt_used: string;
    start_time: string | null;
    duration_seconds: number;
    status: string;
    error_message: string | null;
    blind_code: string | null;
  };
  task: Record<string, unknown>;
  project: {
    folder_path?: string;
    entry_html_file?: string;
    file_count?: number;
    total_lines_of_code?: number;
    sha256_hash?: string;
    files?: string[];
  };
  screenshots: Array<{
    viewport_width: number;
    image_path: string;
    image_url: string;
    exists: boolean;
    has_horizontal_overflow: boolean;
    layout_audit: Record<string, unknown>;
  }>;
  automatic_metrics: Record<
    string,
    {
      raw_score: number;
      raw_value: Record<string, unknown>;
      issues: string[];
    }
  >;
  score: {
    html_validity_score?: number;
    accessibility_score?: number;
    responsive_score?: number;
    design_similarity_score?: number;
    code_quality_score?: number;
    runtime_cleanliness_score?: number;
    weighted_total_score?: number;
    weights_snapshot?: Record<string, number>;
    updated_at?: string | null;
  };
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
  reference_image_url: string | null;
  reference_image_name: string | null;
  has_render_report: boolean;
  runtime_errors: {
    console_errors: string[];
    page_errors: string[];
    failed_requests: Array<{ url?: string; failure?: string } | string>;
    console_warnings: string[];
  };
}
