export interface ApiResponseEnvelope<T> {
  success: boolean;
  data: T;
  message?: string | null;
}

export interface ApiErrorEnvelope {
  success: false;
  error: {
    code: string;
    message: string;
    detail?: unknown;
  };
}

export interface ToolConfigItem {
  name: string;
  agent_name: string;
  fixed_model: string;
  ide_version?: string | null;
  shortcut: string;
  description: string;
}

export interface ScoringWeights {
  html_validity: number;
  accessibility: number;
  responsive: number;
  design_similarity: number;
  code_quality: number;
  runtime_cleanliness: number;
}

export interface RunSummary {
  run_id: string;
  ide_name: string;
  task_id: string;
  prompt_condition: string;
  status: string;
  duration_seconds: number;
  total_loc: number;
  weighted_total_score: number | null;
  start_time: string | null;
}

export interface OverviewResponse {
  kpis: {
    total_runs: number;
    avg_score: number;
    successful_runs: number;
    success_rate: number;
    total_loc: number;
  };
  runs: RunSummary[];
  radar_series: Array<{
    run_id: string;
    ide_name: string;
    values: ScoringWeights;
  }>;
  weights: ScoringWeights;
  tools: Record<string, ToolConfigItem>;
}

export interface TaskItem {
  task_id: string;
  name: string;
  title_vi: string;
  prompt_file: string;
  prompt_text: string;
  reference_image: string;
  reference_image_url: string;
  reference_image_exists: boolean;
  reference_image_size_kb: number | null;
  image_dimensions: [number, number] | null;
  expected_files: string[];
  ui_requirements: string[];
  technical_requirements: string[];
  runs_count: number;
}

export interface SystemConfigResponse {
  settings: {
    executables: Record<string, string>;
    executable_exists: Record<string, boolean>;
    timing: {
      timeout_seconds: number;
      quiet_period_seconds: number;
      cooldown_seconds: number;
    };
    viewports: number[];
  };
  tools: Record<string, ToolConfigItem>;
}
