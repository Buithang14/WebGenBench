import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { API_ENDPOINTS } from "../../../configs/endpoints";
import { apiFetch } from "../../../lib/apiClient";
import type { ScoringWeights, SystemConfigResponse } from "../../../types/api";
import type {
  AgreementResponse,
  BlindSampleDetail,
  BlindSampleItem,
  WeightsSnapshotResponse,
} from "../types/evaluation";

export const evaluationKeys = {
  all: ["evaluation-config"] as const,
  blindSamples: () => [...evaluationKeys.all, "blind-samples"] as const,
  blindSampleDetail: (code: string) => [...evaluationKeys.all, "blind-sample", code] as const,
  agreement: () => [...evaluationKeys.all, "agreement"] as const,
  weights: () => [...evaluationKeys.all, "weights"] as const,
  systemConfig: () => [...evaluationKeys.all, "system"] as const,
};

export function useBlindSamplesQuery() {
  return useQuery({
    queryKey: evaluationKeys.blindSamples(),
    queryFn: () => apiFetch<BlindSampleItem[]>(API_ENDPOINTS.RATING_SAMPLES),
  });
}

export function useBlindSampleDetailQuery(blindCode: string, enabled: boolean) {
  return useQuery({
    queryKey: evaluationKeys.blindSampleDetail(blindCode),
    queryFn: () => apiFetch<BlindSampleDetail>(API_ENDPOINTS.RATING_SAMPLE_DETAIL(blindCode)),
    enabled: Boolean(blindCode) && enabled,
  });
}

export function useRatingAgreementQuery(enabled: boolean) {
  return useQuery({
    queryKey: evaluationKeys.agreement(),
    queryFn: () => apiFetch<AgreementResponse>(API_ENDPOINTS.RATING_AGREEMENT),
    enabled,
  });
}

export function useSubmitBlindRatingMutation(blindCode: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: {
      blind_code: string;
      rater_id: string;
      layout_score: number;
      aesthetics_score: number;
      readability_score: number;
      completeness_score: number;
      comment: string | null;
    }) =>
      apiFetch<{ status: string; average_rating: number }>(API_ENDPOINTS.RATING_SUBMIT, {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: evaluationKeys.blindSampleDetail(blindCode) });
      qc.invalidateQueries({ queryKey: evaluationKeys.agreement() });
    },
  });
}

export function useWeightsSnapshotQuery() {
  return useQuery({
    queryKey: evaluationKeys.weights(),
    queryFn: () => apiFetch<WeightsSnapshotResponse>(API_ENDPOINTS.CONFIG_WEIGHTS),
  });
}

export function useUpdateWeightsMutation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (weights: ScoringWeights) =>
      apiFetch<{ recalculated_runs: number }>(API_ENDPOINTS.CONFIG_WEIGHTS, {
        method: "PUT",
        body: JSON.stringify(weights),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: evaluationKeys.weights() });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
      qc.invalidateQueries({ queryKey: ["reports"] });
    },
  });
}

export function useResetWeightsMutation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () =>
      apiFetch<{ weights: ScoringWeights; recalculated_runs: number }>(API_ENDPOINTS.CONFIG_WEIGHTS_RESET, {
        method: "POST",
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: evaluationKeys.weights() });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
      qc.invalidateQueries({ queryKey: ["reports"] });
    },
  });
}

export function useSystemConfigQuery() {
  return useQuery({
    queryKey: evaluationKeys.systemConfig(),
    queryFn: () => apiFetch<SystemConfigResponse>(API_ENDPOINTS.CONFIG_SYSTEM),
  });
}

export function useUpdateSystemConfigMutation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: {
      executables: Record<string, string>;
      timing: { timeout_seconds: number; quiet_period_seconds: number; cooldown_seconds: number };
      tools: Record<string, { fixed_model: string; agent_name: string }>;
    }) =>
      apiFetch<SystemConfigResponse>(API_ENDPOINTS.CONFIG_SYSTEM, {
        method: "PUT",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: evaluationKeys.systemConfig() });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}
