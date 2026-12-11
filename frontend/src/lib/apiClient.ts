import { buildApiUrl } from "../configs/env";
import type { ApiErrorEnvelope, ApiResponseEnvelope } from "../types/api";

function isApiResponseEnvelope<T>(payload: unknown): payload is ApiResponseEnvelope<T> {
  return (
    typeof payload === "object" &&
    payload !== null &&
    "success" in payload &&
    (payload as { success: unknown }).success === true &&
    "data" in payload
  );
}

function extractErrorMessage(payload: unknown, fallbackStatus: number): string {
  if (typeof payload === "object" && payload !== null) {
    if ("error" in payload) {
      const errEnv = payload as ApiErrorEnvelope;
      if (errEnv.error && typeof errEnv.error.message === "string" && errEnv.error.message) {
        return errEnv.error.message;
      }
    }
    if ("detail" in payload && typeof (payload as { detail: unknown }).detail === "string") {
      return (payload as { detail: string }).detail;
    }
  }
  return `HTTP ${fallbackStatus}`;
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const isFormData = typeof FormData !== "undefined" && init?.body instanceof FormData;
  const extraHeaders = init?.headers as Record<string, string> | undefined;
  const headers: Record<string, string> = isFormData
    ? { ...(extraHeaders ?? {}) }
    : { "Content-Type": "application/json", ...(extraHeaders ?? {}) };

  const res = await fetch(buildApiUrl(path), { ...init, headers });
  if (!res.ok) {
    let message = `HTTP ${res.status}`;
    try {
      const errBody: unknown = await res.json();
      message = extractErrorMessage(errBody, res.status);
    } catch {
      const text = await res.text();
      if (text) {
        message = text;
      }
    }
    throw new Error(message);
  }

  const parsed: unknown = await res.json();
  if (isApiResponseEnvelope<T>(parsed)) {
    return parsed.data;
  }
  return parsed as T;
}
