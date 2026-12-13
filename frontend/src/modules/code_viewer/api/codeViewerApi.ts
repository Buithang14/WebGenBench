import { useQuery } from "@tanstack/react-query";
import { API_ENDPOINTS } from "../../../configs/endpoints";
import { apiFetch } from "../../../lib/apiClient";
import type { RunCodeFileContent, RunCodeFileMeta } from "../types/codeViewer";

export const codeViewerKeys = {
  all: ["code-viewer"] as const,
  files: (runId: string) => [...codeViewerKeys.all, "files", runId] as const,
  fileContent: (runId: string, filePath: string) =>
    [...codeViewerKeys.all, "file-content", runId, filePath] as const,
};

export function useRunFilesQuery(runId: string, enabled: boolean) {
  return useQuery({
    queryKey: codeViewerKeys.files(runId),
    queryFn: () => apiFetch<RunCodeFileMeta[]>(API_ENDPOINTS.RUN_FILES(runId)),
    enabled: Boolean(runId) && enabled,
  });
}

export function useRunFileContentQuery(runId: string, filePath: string, enabled: boolean) {
  return useQuery({
    queryKey: codeViewerKeys.fileContent(runId, filePath),
    queryFn: () => apiFetch<RunCodeFileContent>(API_ENDPOINTS.RUN_FILE_CONTENT(runId, filePath)),
    enabled: Boolean(runId) && Boolean(filePath) && enabled,
  });
}
