export interface ExperimentSummaryItem {
  id: number;
  experiment_id: string;
  description: string | null;
  status: string;
  total_runs: number;
  success_count: number;
  pending_count: number;
  failed_count: number;
  completion_percent: number;
  created_at: string | null;
}

export interface ExperimentStatusSummary {
  experiment_id: string;
  experiment_db_id: number;
  experiment_status: string;
  description: string | null;
  total: number;
  counts: {
    PENDING: number;
    RUNNING: number;
    SUCCESS: number;
    TIMEOUT: number;
    FAILED: number;
  };
  completion_percent: number;
  by_ide: Record<
    string,
    {
      total: number;
      PENDING: number;
      RUNNING: number;
      SUCCESS: number;
      TIMEOUT: number;
      FAILED: number;
      completion_percent: number;
    }
  >;
  runs: Array<{
    run_id: string;
    blind_code: string;
    ide_name: string;
    task_id: string;
    prompt_condition: string;
    repetition_num: number;
    status: string;
    duration_seconds: number;
    total_score: number | null;
    error_message: string | null;
    start_time: string | null;
  }>;
}
