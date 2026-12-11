import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { API_ENDPOINTS } from "../../../configs/endpoints";
import { apiFetch } from "../../../lib/apiClient";
import type { TaskItem } from "../../../types/api";

export const promptKeys = {
  all: ["tasks"] as const,
  list: () => [...promptKeys.all, "list"] as const,
};

export interface CreateTaskInput {
  task_id: string;
  name: string;
  title_vi: string;
  prompt_text: string;
}

export function useTasksQuery() {
  return useQuery({
    queryKey: promptKeys.list(),
    queryFn: () => apiFetch<TaskItem[]>(API_ENDPOINTS.TASKS),
  });
}

export function useCreateTaskMutation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: CreateTaskInput) =>
      apiFetch<TaskItem>(API_ENDPOINTS.TASKS, {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: promptKeys.all });
    },
  });
}

export function useUpdatePromptMutation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ taskId, promptText }: { taskId: string; promptText: string }) =>
      apiFetch<TaskItem>(API_ENDPOINTS.TASK_PROMPT(taskId), {
        method: "PUT",
        body: JSON.stringify({ prompt_text: promptText }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: promptKeys.all });
    },
  });
}

export function useUpdateRequirementsMutation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      taskId,
      uiRequirements,
      technicalRequirements,
    }: {
      taskId: string;
      uiRequirements: string[];
      technicalRequirements: string[];
    }) =>
      apiFetch<TaskItem>(API_ENDPOINTS.TASK_REQUIREMENTS(taskId), {
        method: "PUT",
        body: JSON.stringify({
          ui_requirements: uiRequirements,
          technical_requirements: technicalRequirements,
        }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: promptKeys.all });
    },
  });
}

export function useUploadReferenceImageMutation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ taskId, file }: { taskId: string; file: File }) => {
      const formData = new FormData();
      formData.append("file", file);
      return apiFetch<TaskItem>(API_ENDPOINTS.TASK_REFERENCE_IMAGE(taskId), {
        method: "POST",
        body: formData,
      });
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: promptKeys.all });
    },
  });
}
