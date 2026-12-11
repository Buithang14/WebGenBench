import React, { useState } from "react";
import {
  MdAdd,
  MdAssignment,
  MdCheckCircle,
  MdClose,
  MdCode,
  MdMonitor,
  MdSave,
  MdUpload,
} from "../../../components/icons/MaterialIcons";
import { M3Banner, M3Chip, M3Header, M3LoadingState } from "../../../components/M3Primitives";
import { buildApiUrl } from "../../../configs/env";
import {
  useCreateTaskMutation,
  useTasksQuery,
  useUpdatePromptMutation,
  useUpdateRequirementsMutation,
  useUploadReferenceImageMutation,
} from "../api/promptApi";

export const PromptManagerPage: React.FC = () => {
  const [selectedTaskId, setSelectedTaskId] = useState<string>("");
  const [showCreate, setShowCreate] = useState(false);

  const [newId, setNewId] = useState("");
  const [newName, setNewName] = useState("");
  const [newTitleVi, setNewTitleVi] = useState("");
  const [newPrompt, setNewPrompt] = useState("");

  const [promptDrafts, setPromptDrafts] = useState<Record<string, string>>({});
  const [reqTab, setReqTab] = useState<"ui" | "tech">("ui");
  const [uiReqsDrafts, setUiReqsDrafts] = useState<Record<string, string>>({});
  const [techReqsDrafts, setTechReqsDrafts] = useState<Record<string, string>>({});
  const [uploadState, setUploadState] = useState<{ taskId: string; file: File; preview: string } | null>(null);
  const [feedback, setFeedback] = useState<{ tone: "success" | "error"; text: string } | null>(null);

  const { data: tasks = [], isLoading } = useTasksQuery();
  const createMutation = useCreateTaskMutation();
  const savePromptMutation = useUpdatePromptMutation();
  const saveReqsMutation = useUpdateRequirementsMutation();
  const uploadImageMutation = useUploadReferenceImageMutation();

  const activeId =
    selectedTaskId && tasks.some((t) => t.task_id === selectedTaskId)
      ? selectedTaskId
      : tasks[0]?.task_id ?? "";
  const activeTask = tasks.find((t) => t.task_id === activeId);

  const promptDraft = activeTask ? (promptDrafts[activeId] ?? activeTask.prompt_text) : "";
  const uiReqsText = activeTask ? (uiReqsDrafts[activeId] ?? activeTask.ui_requirements.join("\n")) : "";
  const techReqsText = activeTask
    ? (techReqsDrafts[activeId] ?? activeTask.technical_requirements.join("\n"))
    : "";
  const activeUpload = uploadState?.taskId === activeId ? uploadState : null;

  const handleCreate = () => {
    createMutation.mutate(
      { task_id: newId, name: newName, title_vi: newTitleVi, prompt_text: newPrompt },
      {
        onSuccess: (created) => {
          setSelectedTaskId(created.task_id);
          setShowCreate(false);
          setNewId("");
          setNewName("");
          setNewTitleVi("");
          setNewPrompt("");
          setFeedback({ tone: "success", text: `Đã tạo thành công bài tập [${created.task_id}] ${created.name}!` });
        },
        onError: (err: Error) => setFeedback({ tone: "error", text: err.message }),
      }
    );
  };

  const handleSavePrompt = () => {
    savePromptMutation.mutate(
      { taskId: activeId, promptText: promptDraft },
      {
        onSuccess: () => {
          setPromptDrafts((prev) => {
            const next = { ...prev };
            delete next[activeId];
            return next;
          });
          setFeedback({ tone: "success", text: "Đã lưu nội dung Prompt thành công!" });
        },
        onError: (err: Error) => setFeedback({ tone: "error", text: err.message }),
      }
    );
  };

  const handleSaveReqs = () => {
    saveReqsMutation.mutate(
      {
        taskId: activeId,
        uiRequirements: uiReqsText.split("\n").map((s) => s.trim()).filter(Boolean),
        technicalRequirements: techReqsText.split("\n").map((s) => s.trim()).filter(Boolean),
      },
      {
        onSuccess: () => {
          setUiReqsDrafts((prev) => {
            const next = { ...prev };
            delete next[activeId];
            return next;
          });
          setTechReqsDrafts((prev) => {
            const next = { ...prev };
            delete next[activeId];
            return next;
          });
          setFeedback({ tone: "success", text: "Đã cập nhật danh sách yêu cầu thành công!" });
        },
        onError: (err: Error) => setFeedback({ tone: "error", text: err.message }),
      }
    );
  };

  const handleUploadImage = () => {
    if (!activeUpload) {
      setFeedback({ tone: "error", text: "Vui lòng chọn tệp ảnh." });
      return;
    }
    uploadImageMutation.mutate(
      { taskId: activeId, file: activeUpload.file },
      {
        onSuccess: () => {
          setUploadState(null);
          setFeedback({ tone: "success", text: "Đã lưu ảnh thiết kế mẫu thành công!" });
        },
        onError: (err: Error) => setFeedback({ tone: "error", text: err.message }),
      }
    );
  };

  if (isLoading) {
    return <M3LoadingState message="Đang nạp danh sách bài tập..." />;
  }

  return (
    <div className="space-y-6">
      <M3Header
        title="Quản Lý Bài Tập & Nạp Prompt"
        subtitle="Chỉnh sửa Prompt chuẩn, yêu cầu UI/Kỹ thuật và ảnh thiết kế mẫu đối chiếu (Design Ground Truth)"
        icon={<MdAssignment className="w-8 h-8" />}
      />

      {feedback && <M3Banner tone={feedback.tone}>{feedback.text}</M3Banner>}

      <div className="m3-card flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div className="flex-1">
          <label className="block text-xs font-bold text-m3-onSurfaceVariant mb-1.5">
            Chọn Bài Tập Cần Quản Lý (T01 → T08):
          </label>
          <select
            value={activeId}
            onChange={(e) => setSelectedTaskId(e.target.value)}
            className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3.5 py-2.5 text-sm font-semibold focus:border-m3-primary focus:outline-none"
          >
            {tasks.map((t) => (
              <option key={t.task_id} value={t.task_id}>
                [{t.task_id}] {t.name} - {t.title_vi}
              </option>
            ))}
          </select>
        </div>

        <button
          type="button"
          onClick={() => setShowCreate((v) => !v)}
          className="inline-flex items-center justify-center gap-2 rounded-full bg-m3-primary px-5 py-2.5 text-sm font-bold text-m3-onPrimary shadow-sm hover:opacity-90"
        >
          {showCreate ? <MdClose className="w-4 h-4" /> : <MdAdd className="w-4 h-4" />}
          <span>{showCreate ? "Đóng biểu mẫu" : "Thêm / Tạo bài tập mới"}</span>
        </button>
      </div>

      {showCreate && (
        <div className="m3-card-elevated space-y-4">
          <h2 className="font-bold text-base text-m3-primary">Biểu mẫu tạo bài tập Benchmark mới</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-bold mb-1">Mã bài tập (Task ID):</label>
              <input
                value={newId}
                onChange={(e) => setNewId(e.target.value)}
                placeholder="Ví dụ: T09"
                className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-bold mb-1">Tên tiếng Anh (Name):</label>
              <input
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                placeholder="Ví dụ: Contact Form"
                className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-bold mb-1">Tiêu đề tiếng Việt:</label>
              <input
                value={newTitleVi}
                onChange={(e) => setNewTitleVi(e.target.value)}
                placeholder="Ví dụ: Biểu mẫu liên hệ hiện đại"
                className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-sm"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Nội dung Prompt chuẩn ban đầu:</label>
            <textarea
              rows={4}
              value={newPrompt}
              onChange={(e) => setNewPrompt(e.target.value)}
              placeholder="Hãy viết mô tả yêu cầu chi tiết cho AI Agent sinh mã..."
              className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest p-3 text-sm"
            />
          </div>
          <div className="flex gap-3">
            <button
              type="button"
              disabled={createMutation.isPending}
              onClick={handleCreate}
              className="inline-flex items-center gap-2 rounded-full bg-m3-primary px-5 py-2 text-sm font-bold text-m3-onPrimary"
            >
              <MdSave className="w-4 h-4" />
              <span>{createMutation.isPending ? "Đang lưu..." : "Lưu Bài Tập Mới"}</span>
            </button>
          </div>
        </div>
      )}

      {activeTask && (
        <>
          <div className="m3-card-elevated flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3.5">
              <div className="rounded-xl bg-m3-primary px-4 py-2.5 text-lg font-extrabold text-m3-onPrimary">
                {activeTask.task_id}
              </div>
              <div>
                <div className="text-lg font-bold">{activeTask.name}</div>
                <div className="text-sm text-m3-onSurfaceVariant">{activeTask.title_vi}</div>
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              <M3Chip label={activeTask.expected_files.join(", ")} tone="primary" />
              <M3Chip label={`${activeTask.ui_requirements.length} Yêu cầu UI`} tone="secondary" />
              <M3Chip label={`${activeTask.technical_requirements.length} Yêu cầu Kỹ thuật`} tone="tertiary" />
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-7 space-y-6">
              <div className="m3-card space-y-3">
                <div className="flex items-center gap-2 font-bold text-base">
                  <MdCode className="w-5 h-5 text-m3-primary" />
                  <span>1. Ô Soạn Thảo Prompt Chuẩn (Câu Lệnh)</span>
                </div>
                <textarea
                  rows={11}
                  value={promptDraft}
                  onChange={(e) => setPromptDrafts((prev) => ({ ...prev, [activeId]: e.target.value }))}
                  className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest p-3.5 font-mono text-xs md:text-sm leading-relaxed focus:border-m3-primary focus:outline-none"
                />
                <button
                  type="button"
                  disabled={savePromptMutation.isPending}
                  onClick={handleSavePrompt}
                  className="inline-flex items-center gap-2 rounded-full bg-m3-primary px-5 py-2 text-sm font-bold text-m3-onPrimary hover:opacity-90"
                >
                  <MdSave className="w-4 h-4" />
                  <span>{savePromptMutation.isPending ? "Đang lưu..." : "Lưu Prompt"}</span>
                </button>
              </div>

              <div className="m3-card space-y-3">
                <div className="flex items-center gap-2 font-bold text-base">
                  <MdAssignment className="w-5 h-5 text-m3-primary" />
                  <span>2. Danh Sách Yêu Cầu Giao Diện & Kỹ Thuật</span>
                </div>

                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => setReqTab("ui")}
                    className={`rounded-full px-4 py-1.5 text-xs font-bold ${
                      reqTab === "ui"
                        ? "bg-m3-primary text-m3-onPrimary"
                        : "bg-m3-surfaceContainer text-m3-onSurfaceVariant"
                    }`}
                  >
                    Yêu Cầu Giao Diện (UI)
                  </button>
                  <button
                    type="button"
                    onClick={() => setReqTab("tech")}
                    className={`rounded-full px-4 py-1.5 text-xs font-bold ${
                      reqTab === "tech"
                        ? "bg-m3-primary text-m3-onPrimary"
                        : "bg-m3-surfaceContainer text-m3-onSurfaceVariant"
                    }`}
                  >
                    Yêu Cầu Kỹ Thuật (Technical)
                  </button>
                </div>

                {reqTab === "ui" ? (
                  <textarea
                    rows={6}
                    value={uiReqsText}
                    onChange={(e) => setUiReqsDrafts((prev) => ({ ...prev, [activeId]: e.target.value }))}
                    placeholder="Nhập mỗi yêu cầu UI trên một dòng..."
                    className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest p-3 text-sm"
                  />
                ) : (
                  <textarea
                    rows={6}
                    value={techReqsText}
                    onChange={(e) => setTechReqsDrafts((prev) => ({ ...prev, [activeId]: e.target.value }))}
                    placeholder="Nhập mỗi yêu cầu kỹ thuật trên một dòng..."
                    className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest p-3 text-sm"
                  />
                )}

                <button
                  type="button"
                  disabled={saveReqsMutation.isPending}
                  onClick={handleSaveReqs}
                  className="inline-flex items-center gap-2 rounded-full border border-m3-outlineVariant bg-m3-surfaceContainer px-5 py-2 text-sm font-bold hover:bg-m3-surfaceContainerHigh"
                >
                  <MdCheckCircle className="w-4 h-4 text-m3-primary" />
                  <span>{saveReqsMutation.isPending ? "Đang lưu..." : "Lưu Danh Sách Yêu Cầu"}</span>
                </button>
              </div>
            </div>

            <div className="lg:col-span-5">
              <div className="m3-card space-y-4">
                <div className="flex items-center gap-2 font-bold text-base">
                  <MdMonitor className="w-5 h-5 text-m3-primary" />
                  <span>3. Khung Nạp Ảnh Thiết Kế Mẫu (Design Reference)</span>
                </div>
                <div className="text-xs text-m3-onSurfaceVariant">
                  Đường dẫn ảnh mẫu: <code className="font-mono">{activeTask.reference_image}</code>
                </div>

                {activeTask.reference_image_exists ? (
                  <div className="space-y-1.5">
                    <img
                      src={buildApiUrl(`${activeTask.reference_image_url}?t=${activeTask.reference_image_size_kb ?? 1}`)}
                      alt={activeTask.task_id}
                      className="w-full rounded-xl border border-m3-outlineVariant"
                    />
                    <div className="text-xs text-center text-m3-onSurfaceVariant">
                      Ảnh mẫu chuẩn:{" "}
                      {activeTask.image_dimensions
                        ? `${activeTask.image_dimensions[0]}×${activeTask.image_dimensions[1]} px`
                        : "N/A"}{" "}
                      ({activeTask.reference_image_size_kb ?? 0} KB)
                    </div>
                  </div>
                ) : (
                  <M3Banner tone="warning">Chưa có ảnh thiết kế mẫu cho bài tập này.</M3Banner>
                )}

                <div className="pt-2 border-t border-m3-outlineVariant/60 space-y-3">
                  <label className="block text-xs font-bold text-m3-onSurfaceVariant">
                    Tải ảnh thiết kế mẫu mới lên (PNG / JPG):
                  </label>
                  <input
                    type="file"
                    accept="image/png,image/jpeg"
                    onChange={(e) => {
                      const f = e.target.files?.[0] ?? null;
                      setUploadState(f ? { taskId: activeId, file: f, preview: URL.createObjectURL(f) } : null);
                    }}
                    className="block w-full text-xs text-m3-onSurfaceVariant file:mr-3 file:rounded-full file:border-0 file:bg-m3-primaryContainer file:px-4 file:py-2 file:text-xs file:font-bold file:text-m3-onPrimaryContainer"
                  />

                  {activeUpload && (
                    <div className="space-y-2">
                      <img src={activeUpload.preview} alt="Preview" className="w-full rounded-xl border border-m3-primary" />
                      <button
                        type="button"
                        disabled={uploadImageMutation.isPending}
                        onClick={handleUploadImage}
                        className="w-full inline-flex items-center justify-center gap-2 rounded-full bg-m3-primary px-4 py-2.5 text-sm font-bold text-m3-onPrimary"
                      >
                        <MdUpload className="w-4 h-4" />
                        <span>
                          {uploadImageMutation.isPending ? "Đang tải lên..." : "Xác nhận & Lưu ảnh làm Design Reference"}
                        </span>
                      </button>
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
