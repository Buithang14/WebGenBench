export interface JobStatus {
  job_id: string;
  job_type: string;
  status: string;
  progress_percent: number;
  message: string;
  started_at: string;
  finished_at: string | null;
  result: Record<string, unknown> | null;
  error: string | null;
  events: Array<{
    run_id?: string;
    status?: string;
    message?: string;
    timestamp?: string;
  }>;
}

export interface ActiveJobResponse {
  is_busy: boolean;
  active_job: JobStatus | null;
  latest_job: JobStatus | null;
}

export interface LogStreamFrame {
  type: "snapshot" | "append";
  lines: string[];
}
