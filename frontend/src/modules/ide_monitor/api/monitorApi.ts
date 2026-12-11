import { useCallback } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { API_ENDPOINTS, WS_ENDPOINTS } from "../../../configs/endpoints";
import { useWebSocket } from "../../../hooks/useWebSocket";
import { apiFetch } from "../../../lib/apiClient";
import type { ActiveJobResponse, JobStatus, LogStreamFrame } from "../types/monitor";

export const monitorKeys = {
  all: ["ide-monitor"] as const,
  activeJob: () => [...monitorKeys.all, "active-job"] as const,
  recentLogs: () => [...monitorKeys.all, "recent-logs"] as const,
};

export function useActiveJobQuery() {
  return useQuery({
    queryKey: monitorKeys.activeJob(),
    queryFn: () => apiFetch<ActiveJobResponse>(API_ENDPOINTS.JOBS_ACTIVE),
  });
}

export function useCancelJobMutation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (jobId: string) =>
      apiFetch<JobStatus>(API_ENDPOINTS.JOB_CANCEL(jobId), {
        method: "POST",
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: monitorKeys.activeJob() });
    },
  });
}

export function useJobProgressStream(
  activeJob: JobStatus | null,
  onSnapshot: (snap: JobStatus) => void
): void {
  const qc = useQueryClient();
  const enabled = Boolean(activeJob && activeJob.status === "RUNNING");
  const wsPath = enabled && activeJob ? WS_ENDPOINTS.JOB_PROGRESS(activeJob.job_id) : null;

  const handleMessage = useCallback(
    (snap: JobStatus) => {
      onSnapshot(snap);
      if (snap.status !== "RUNNING") {
        qc.invalidateQueries({ queryKey: ["dashboard"] });
        qc.invalidateQueries({ queryKey: ["comparison"] });
        qc.invalidateQueries({ queryKey: ["benchmark-run"] });
        qc.invalidateQueries({ queryKey: monitorKeys.activeJob() });
      } else {
        qc.invalidateQueries({ queryKey: ["benchmark-run", "status"] });
      }
    },
    [onSnapshot, qc]
  );

  useWebSocket<JobStatus>({
    path: wsPath,
    enabled,
    onMessage: handleMessage,
  });
}

export function useLiveLogsStream(onFrame: (frame: LogStreamFrame) => void): void {
  useWebSocket<LogStreamFrame>({
    path: WS_ENDPOINTS.LIVE_LOGS,
    enabled: true,
    onMessage: onFrame,
  });
}
