import { useQuery } from "@tanstack/react-query";
import { API_ENDPOINTS } from "../../../configs/endpoints";
import { buildApiUrl } from "../../../configs/env";
import { apiFetch } from "../../../lib/apiClient";
import type { AnalyticsReportResponse } from "../types/reports";

export const reportsKeys = {
  all: ["reports"] as const,
  experiments: () => [...reportsKeys.all, "experiments"] as const,
  report: (experimentId: string) => [...reportsKeys.all, "analytics-report", experimentId] as const,
};

export function useAnalyticsExperimentsQuery() {
  return useQuery({
    queryKey: reportsKeys.experiments(),
    queryFn: () => apiFetch<string[]>(API_ENDPOINTS.ANALYTICS_EXPERIMENTS),
  });
}

export function useAnalyticsReportQuery(experimentId: string) {
  return useQuery({
    queryKey: reportsKeys.report(experimentId),
    queryFn: () =>
      apiFetch<AnalyticsReportResponse>(
        `${API_ENDPOINTS.ANALYTICS_REPORT}?experiment_id=${encodeURIComponent(experimentId)}`
      ),
  });
}

export function getCsvExportUrl(tableKey: string, experimentId: string): string {
  return buildApiUrl(
    `${API_ENDPOINTS.EXPORT_CSV(tableKey)}?experiment_id=${encodeURIComponent(experimentId)}`
  );
}

export function getJsonExportUrl(experimentId: string): string {
  return buildApiUrl(`${API_ENDPOINTS.EXPORT_JSON}?experiment_id=${encodeURIComponent(experimentId)}`);
}

export function getMarkdownExportUrl(experimentId: string): string {
  return buildApiUrl(`${API_ENDPOINTS.EXPORT_MARKDOWN}?experiment_id=${encodeURIComponent(experimentId)}`);
}
