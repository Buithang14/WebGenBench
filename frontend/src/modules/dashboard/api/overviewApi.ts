import { useQuery } from "@tanstack/react-query";
import { API_ENDPOINTS } from "../../../configs/endpoints";
import { apiFetch } from "../../../lib/apiClient";
import type { OverviewResponse } from "../../../types/api";

export const dashboardKeys = {
  all: ["dashboard"] as const,
  overview: () => [...dashboardKeys.all, "overview"] as const,
};

export function useOverviewQuery() {
  return useQuery({
    queryKey: dashboardKeys.overview(),
    queryFn: () => apiFetch<OverviewResponse>(API_ENDPOINTS.OVERVIEW),
    staleTime: 30_000,
  });
}
