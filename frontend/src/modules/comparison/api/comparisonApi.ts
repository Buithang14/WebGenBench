import { useQuery } from "@tanstack/react-query";
import { API_ENDPOINTS } from "../../../configs/endpoints";
import { apiFetch } from "../../../lib/apiClient";
import type { RunSummary } from "../../../types/api";
import type { RunDetailResponse } from "../types/comparison";

export const comparisonKeys = {
  all: ["comparison"] as const,
  runs: () => [...comparisonKeys.all, "runs"] as const,
  runDetail: (runId: string) => [...comparisonKeys.all, "run-detail", runId] as const,
};

export function useRunsListQuery() {
  return useQuery({
    queryKey: comparisonKeys.runs(),
    queryFn: () => apiFetch<RunSummary[]>(API_ENDPOINTS.RUNS),
  });
}

export function useRunDetailQuery(runId: string) {
  return useQuery({
    queryKey: comparisonKeys.runDetail(runId),
    queryFn: () => apiFetch<RunDetailResponse>(API_ENDPOINTS.RUN_DETAIL(runId)),
    enabled: Boolean(runId),
  });
}
