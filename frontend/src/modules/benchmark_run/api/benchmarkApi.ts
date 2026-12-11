import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { API_ENDPOINTS } from "../../../configs/endpoints";
import { apiFetch } from "../../../lib/apiClient";
import type { JobStatus } from "../../ide_monitor/types/monitor";
import type { ExperimentStatusSummary, ExperimentSummaryItem } from "../types/benchmark";

export const benchmarkKeys = {
  all: ["benchmark-run"] as const,
  experiments: () => [...benchmarkKeys.all, "experiments"] as const,
  status: (expId: string) => [...benchmarkKeys.all, "status", expId] as const,
};

export function useExperimentsListQuery() {
  return useQuery({
    queryKey: benchmarkKeys.experiments(),
    queryFn: () => apiFetch<ExperimentSummaryItem[]>(API_ENDPOINTS.EXPERIMENTS),
  });
}

export function useExperimentStatusQuery(experimentId: string, enabled: boolean) {
  return useQuery({
    queryKey: benchmarkKeys.status(experimentId),
    queryFn: () => apiFetch<ExperimentStatusSummary>(API_ENDPOINTS.EXPERIMENT_STATUS(experimentId)),
    enabled: Boolean(experimentId) && enabled,
  });
}

export function useGenerateMatrixMutation(experimentId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ repetitions }: { repetitions: number }) =>
      apiFetch<{ total_planned: number; created_count: number; skipped_existing_count: number }>(
        API_ENDPOINTS.EXPERIMENTS_MATRIX,
        {
          method: "POST",
          body: JSON.stringify({
            experiment_id: experimentId,
            repetitions,
            seed: 42,
            overwrite: false,
          }),
        }
      ),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: benchmarkKeys.all });
    },
  });
}

export function useStartSingleRunMutation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: {
      ide_name: string;
      task_id: string;
      condition: "text_only" | "text_image";
      run_id: string | null;
      timeout_seconds: number;
      quiet_period_seconds: number;
    }) =>
      apiFetch<JobStatus>(API_ENDPOINTS.JOBS_SINGLE_RUN, {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: benchmarkKeys.all });
    },
  });
}

export function useReEvaluateMutation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ runId, taskId }: { runId: string; taskId: string }) =>
      apiFetch<JobStatus>(
        `${API_ENDPOINTS.JOBS_RE_EVALUATE(runId)}?task_id=${encodeURIComponent(taskId)}`,
        { method: "POST" }
      ),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: benchmarkKeys.all });
    },
  });
}

export function useStartBatchRunMutation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: {
      experiment_id: string;
      ide_filter: string | null;
      task_filter: string | null;
      limit: number | null;
      retry_failed: boolean;
    }) =>
      apiFetch<JobStatus>(API_ENDPOINTS.JOBS_BATCH_RUN, {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: benchmarkKeys.all });
    },
  });
}
