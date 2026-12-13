import React, { useCallback, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  MdAssignment,
  MdCheckCircle,
  MdError,
  MdGridOn,
  MdPlayArrow,
  MdRefresh,
  MdRestartAlt,
  MdRocketLaunch,
  MdSchedule,
} from "../../../components/icons/MaterialIcons";
import { M3Banner, M3Card, M3Chip, M3Header } from "../../../components/M3Primitives";
import { buildApiUrl } from "../../../configs/env";
import { useRunsListQuery } from "../../comparison/api/comparisonApi";
import { useSystemConfigQuery } from "../../evaluation_config/api/evaluationApi";
import {
  useActiveJobQuery,
  useCancelJobMutation,
  useJobProgressStream,
  useLiveLogsStream,
} from "../../ide_monitor/api/monitorApi";
import { ActiveJobBanner } from "../../ide_monitor/components/ActiveJobBanner";
import { LiveLogConsole } from "../../ide_monitor/components/LiveLogConsole";
import type { JobStatus, LogStreamFrame } from "../../ide_monitor/types/monitor";
import { useTasksQuery } from "../../prompt_manager/api/promptApi";
import {
  benchmarkKeys,
  useExperimentStatusQuery,
  useExperimentsListQuery,
  useGenerateMatrixMutation,
  useReEvaluateMutation,
  useStartBatchRunMutation,
  useStartSingleRunMutation,
} from "../api/benchmarkApi";

export const BenchmarkRunPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [modeTab, setModeTab] = useState<"single" | "batch">("single");

  const [selectedIde, setSelectedIde] = useState("cursor");
  const [selectedTaskId, setSelectedTaskId] = useState("T01");
  const [condition, setCondition] = useState<"text_only" | "text_image">("text_only");
  const [customRunId, setCustomRunId] = useState("");
  const [timeoutSec, setTimeoutSec] = useState(180);
  const [quietSec, setQuietSec] = useState(10);
  const [showPromptPreview, setShowPromptPreview] = useState(false);

  const [selectedExpId, setSelectedExpId] = useState("exp_main_144");
  const [genReps, setGenReps] = useState(3);
  const [batchIdeFilter, setBatchIdeFilter] = useState("ALL");
  const [batchTaskFilter, setBatchTaskFilter] = useState("ALL");
  const [batchLimit, setBatchLimit] = useState(2);
  const [retryFailedChk, setRetryFailedChk] = useState(false);
  const [tblStatusFilter, setTblStatusFilter] = useState<string[]>([
    "PENDING",
    "RUNNING",
    "SUCCESS",
    "TIMEOUT",
    "FAILED",
  ]);

  const [activeJob, setActiveJob] = useState<JobStatus | null>(null);
  const [feedback, setFeedback] = useState<{ tone: "success" | "error" | "info"; text: string } | null>(null);
  const [logLines, setLogLines] = useState<string[]>([]);

  const { data: sysCfg } = useSystemConfigQuery();
  const { data: tasks = [] } = useTasksQuery();
  const { data: allRuns = [] } = useRunsListQuery();
  const { data: experiments = [] } = useExperimentsListQuery();
  const { data: activeJobSummary } = useActiveJobQuery();

  const expOptions = Array.from(new Set(["exp_main_144", ...experiments.map((e) => e.experiment_id)]));
  const expExists = experiments.some((e) => e.experiment_id === selectedExpId);
  const { data: expStatus } = useExperimentStatusQuery(selectedExpId, expExists && modeTab === "batch");

  const effectiveActiveJob = activeJob ?? activeJobSummary?.active_job ?? null;

  const handleJobSnapshot = useCallback((snap: JobStatus) => {
    setActiveJob(snap);
    if (snap.status !== "RUNNING") {
      setFeedback({
        tone: snap.status === "COMPLETED" ? "success" : snap.status === "CANCELLED" ? "info" : "error",
        text: snap.message,
      });
    }
  }, []);

  const handleLogFrame = useCallback((frame: LogStreamFrame) => {
    if (frame.type === "snapshot") {
      setLogLines(frame.lines);
    } else if (frame.type === "append") {
      setLogLines((prev) => [...prev, ...frame.lines].slice(-120));
    }
  }, []);

  useJobProgressStream(effectiveActiveJob, handleJobSnapshot);
  useLiveLogsStream(handleLogFrame);

  const singleRunMutation = useStartSingleRunMutation();
  const reEvalMutation = useReEvaluateMutation();
  const genMatrixMutation = useGenerateMatrixMutation(selectedExpId);
  const batchRunMutation = useStartBatchRunMutation();
  const cancelJobMutation = useCancelJobMutation();

  const activeTask = tasks.find((t) => t.task_id === selectedTaskId) ?? tasks[0];
  const toolEntries = sysCfg ? Object.entries(sysCfg.tools) : [];
  const isJobRunning = effectiveActiveJob?.status === "RUNNING";

  const cliPreview = [
    `python main.py run-batch --experiment-id ${selectedExpId}`,
    batchIdeFilter !== "ALL" ? `--ide ${batchIdeFilter}` : "",
    batchTaskFilter !== "ALL" ? `--task ${batchTaskFilter}` : "",
    batchLimit > 0 ? `--limit ${batchLimit}` : "",
    retryFailedChk ? "--retry-failed" : "",
  ]
    .filter(Boolean)
    .join(" ");

  const matrixRuns = (expStatus?.runs ?? []).filter((r) => tblStatusFilter.includes(r.status));

  const handleStartSingle = () => {
    singleRunMutation.mutate(
      {
        ide_name: selectedIde,
        task_id: activeTask?.task_id ?? selectedTaskId,
        condition,
        run_id: customRunId.trim() || null,
        timeout_seconds: timeoutSec,
        quiet_period_seconds: quietSec,
      },
      {
        onSuccess: (job) => {
          setActiveJob(job);
          setFeedback({ tone: "info", text: "Đã khởi động phiên chạy đơn lẻ trên desktop Windows..." });
        },
        onError: (err: Error) => setFeedback({ tone: "error", text: err.message }),
      }
    );
  };

  const handleReEval = () => {
    let targetId = customRunId.trim();
    if (!targetId) {
      const matched = allRuns.filter((r) => r.task_id === selectedTaskId && r.ide_name === selectedIde);
      targetId = matched[matched.length - 1]?.run_id ?? "";
    }
    if (!targetId) {
      setFeedback({
        tone: "error",
        text: "Vui lòng nhập Run ID cần chấm điểm lại hoặc chạy ít nhất 1 lượt trước.",
      });
      return;
    }
    reEvalMutation.mutate(
      { runId: targetId, taskId: selectedTaskId },
      {
        onSuccess: (job) => {
          setActiveJob(job);
          setFeedback({ tone: "info", text: "Đang render Playwright & chấm điểm lại..." });
        },
        onError: (err: Error) => setFeedback({ tone: "error", text: err.message }),
      }
    );
  };

  const handleGenerateMatrix = () => {
    genMatrixMutation.mutate(
      { repetitions: genReps },
      {
        onSuccess: (res) => {
          setFeedback({
            tone: "success",
            text: `Đã đồng bộ ma trận '${selectedExpId}': tổng ${res.total_planned} lượt (tạo mới ${res.created_count}, giữ nguyên ${res.skipped_existing_count}).`,
          });
        },
        onError: (err: Error) => setFeedback({ tone: "error", text: err.message }),
      }
    );
  };

  const handleStartBatch = (forceRetry: boolean) => {
    batchRunMutation.mutate(
      {
        experiment_id: selectedExpId,
        ide_filter: batchIdeFilter === "ALL" ? null : batchIdeFilter,
        task_filter: batchTaskFilter === "ALL" ? null : batchTaskFilter,
        limit: batchLimit > 0 ? batchLimit : null,
        retry_failed: forceRetry || retryFailedChk,
      },
      {
        onSuccess: (job) => {
          setActiveJob(job);
          setFeedback({ tone: "info", text: "Đang chạy GUI Automation hàng loạt theo hàng đợi..." });
        },
        onError: (err: Error) => setFeedback({ tone: "error", text: err.message }),
      }
    );
  };

  return (
    <div className="space-y-6">
      <M3Header
        title="Khu Vực Điều Khiển Chạy Thí Nghiệm"
        subtitle="Điều khiển GUI Automation trên desktop Windows, theo dõi tiến độ realtime qua WebSocket và quản lý ma trận 144 lượt"
        icon={<MdRocketLaunch className="w-8 h-8" />}
      />

      {feedback && <M3Banner tone={feedback.tone}>{feedback.text}</M3Banner>}

      {effectiveActiveJob && (
        <ActiveJobBanner
          activeJob={effectiveActiveJob}
          isCancelling={cancelJobMutation.isPending}
          onCancel={() =>
            cancelJobMutation.mutate(effectiveActiveJob.job_id, {
              onSuccess: (job) => setActiveJob(job),
              onError: (err: Error) => setFeedback({ tone: "error", text: err.message }),
            })
          }
        />
      )}

      <div className="flex flex-wrap gap-2 border-b border-m3-outlineVariant pb-2">
        {[
          { id: "single", label: "Chạy Đơn Lẻ (Single Run)" },
          { id: "batch", label: "Quản Lý & Chạy Hàng Loạt 144 Lượt (Batch Runner)" },
        ].map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setModeTab(t.id as "single" | "batch")}
            className={`rounded-full px-4 py-2 text-sm font-semibold ${
              modeTab === t.id
                ? "bg-m3-primary text-m3-onPrimary"
                : "bg-m3-surfaceContainer text-m3-onSurfaceVariant hover:bg-m3-surfaceContainerHigh"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {modeTab === "single" ? (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-7 m3-card space-y-4">
            <h2 className="font-bold text-base">Cấu Hình Chạy Đơn Lẻ</h2>

            <div>
              <label className="block text-xs font-bold mb-1">1. Chọn Công cụ IDE AI:</label>
              <select
                value={selectedIde}
                onChange={(e) => setSelectedIde(e.target.value)}
                className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2.5 text-sm font-semibold"
              >
                {toolEntries.map(([k, v]) => (
                  <option key={k} value={k}>
                    {v.name} ({v.agent_name} - {v.fixed_model})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-bold mb-1">2. Chọn Bài tập (T01 → T08):</label>
              <select
                value={selectedTaskId}
                onChange={(e) => setSelectedTaskId(e.target.value)}
                className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2.5 text-sm font-semibold"
              >
                {tasks.map((t) => (
                  <option key={t.task_id} value={t.task_id}>
                    [{t.task_id}] {t.name} - {t.title_vi}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-bold mb-1.5">3. Chọn Điều kiện thực nghiệm:</label>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {[
                  { id: "text_only", label: "Chỉ có chữ (Text-only)" },
                  { id: "text_image", label: "Chữ + Ảnh thiết kế (Text + Image)" },
                ].map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => setCondition(opt.id as "text_only" | "text_image")}
                    className={`rounded-xl border px-3.5 py-2.5 text-sm font-semibold text-left ${
                      condition === opt.id
                        ? "bg-m3-primaryContainer border-m3-primary text-m3-onPrimaryContainer"
                        : "bg-m3-surfaceContainerLowest border-m3-outlineVariant"
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold mb-1">Mã định danh lần chạy (Run ID - Tùy chọn):</label>
              <input
                value={customRunId}
                onChange={(e) => setCustomRunId(e.target.value)}
                placeholder="Để trống để tự động sinh (ví dụ: cursor_T01_text_only_rep1)"
                className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-sm"
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <div className="flex justify-between text-xs font-bold mb-1">
                  <span>Timeout (giây):</span>
                  <span className="text-m3-primary">{timeoutSec}s</span>
                </div>
                <input
                  type="range"
                  min={60}
                  max={600}
                  step={30}
                  value={timeoutSec}
                  onChange={(e) => setTimeoutSec(Number(e.target.value))}
                  className="w-full accent-m3-primary"
                />
              </div>
              <div>
                <div className="flex justify-between text-xs font-bold mb-1">
                  <span>Quiet period (giây):</span>
                  <span className="text-m3-primary">{quietSec}s</span>
                </div>
                <input
                  type="range"
                  min={5}
                  max={30}
                  step={1}
                  value={quietSec}
                  onChange={(e) => setQuietSec(Number(e.target.value))}
                  className="w-full accent-m3-primary"
                />
              </div>
            </div>

            <div className="flex flex-wrap gap-3 pt-2">
              <button
                type="button"
                disabled={isJobRunning || singleRunMutation.isPending}
                onClick={handleStartSingle}
                className="flex-1 inline-flex items-center justify-center gap-2 rounded-full bg-m3-primary px-5 py-2.5 text-sm font-bold text-m3-onPrimary disabled:opacity-40"
              >
                <MdPlayArrow className="w-4 h-4" />
                <span>Bắt đầu Chạy & Chấm điểm</span>
              </button>
              <button
                type="button"
                disabled={isJobRunning || reEvalMutation.isPending}
                onClick={handleReEval}
                className="inline-flex items-center justify-center gap-2 rounded-full border border-m3-outlineVariant px-5 py-2.5 text-sm font-bold hover:bg-m3-surfaceContainer disabled:opacity-40"
              >
                <MdRestartAlt className="w-4 h-4" />
                <span>Chấm điểm lại</span>
              </button>
            </div>
          </div>

          <div className="lg:col-span-5 m3-card space-y-4">
            <h2 className="font-bold text-base flex items-center gap-2">
              <MdAssignment className="w-5 h-5 text-m3-primary" />
              <span>Thông Tin Đề Bài & Ảnh Thiết Kế Mẫu</span>
            </h2>
            {activeTask && (
              <>
                <div className="text-sm">
                  <b>Bài tập:</b> <code>[{activeTask.task_id}] {activeTask.name}</code> — <i>{activeTask.title_vi}</i>
                </div>
                {activeTask.reference_image_exists && (
                  <img
                    src={buildApiUrl(activeTask.reference_image_url)}
                    alt={activeTask.task_id}
                    className="w-full rounded-xl border border-m3-outlineVariant"
                  />
                )}
                <div>
                  <button
                    type="button"
                    onClick={() => setShowPromptPreview((v) => !v)}
                    className="text-xs font-bold text-m3-primary hover:underline"
                  >
                    {showPromptPreview ? "Ẩn Prompt chuẩn" : "Xem trước Prompt chuẩn"}
                  </button>
                  {showPromptPreview && (
                    <pre className="mt-2 max-h-60 overflow-auto rounded-xl bg-m3-consoleSurface p-3 text-xs text-m3-consoleText whitespace-pre-wrap">
                      {activeTask.prompt_text}
                    </pre>
                  )}
                </div>
              </>
            )}
          </div>
        </div>
      ) : (
        <div className="space-y-6">
          <div className="m3-card grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
            <div className="md:col-span-2">
              <label className="block text-xs font-bold mb-1">Chiến dịch thực nghiệm (Experiment ID):</label>
              <select
                value={selectedExpId}
                onChange={(e) => setSelectedExpId(e.target.value)}
                className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-sm font-semibold"
              >
                {expOptions.map((id) => (
                  <option key={id} value={id}>
                    {id}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-bold mb-1">Số lần lặp (Reps):</label>
              <input
                type="number"
                min={1}
                max={5}
                value={genReps}
                onChange={(e) => setGenReps(Number(e.target.value))}
                className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-sm"
              />
            </div>
            <button
              type="button"
              disabled={genMatrixMutation.isPending}
              onClick={handleGenerateMatrix}
              className="inline-flex items-center justify-center gap-2 rounded-full border border-m3-primary bg-m3-primaryContainer px-4 py-2 text-sm font-bold text-m3-onPrimaryContainer"
            >
              <MdGridOn className="w-4 h-4" />
              <span>Sinh Ma Trận 144 Lượt</span>
            </button>
          </div>

          {!expExists || !expStatus ? (
            <M3Banner tone="info">
              Chiến dịch <b>{selectedExpId}</b> chưa có trong CSDL SQLite. Nhấn <b>Sinh Ma Trận 144 Lượt</b> ở trên để
              tạo hàng đợi thực nghiệm.
            </M3Banner>
          ) : (
            <>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                <M3Card
                  value={expStatus.total}
                  label="Tổng lượt ma trận"
                  secondary={`Trạng thái: ${expStatus.experiment_status}`}
                  badge="Matrix"
                />
                <M3Card
                  value={expStatus.counts.SUCCESS}
                  label="Hoàn thành (SUCCESS)"
                  secondary={`${expStatus.completion_percent}% tiến độ`}
                  badge="Success"
                  badgeTone="success"
                  icon={<MdCheckCircle className="w-3.5 h-3.5" />}
                />
                <M3Card
                  value={expStatus.counts.PENDING + expStatus.counts.RUNNING}
                  label="Đang chờ / Đang chạy"
                  secondary={`Pending: ${expStatus.counts.PENDING} | Running: ${expStatus.counts.RUNNING}`}
                  badge="Pending"
                  badgeTone="neutral"
                  icon={<MdSchedule className="w-3.5 h-3.5" />}
                />
                <M3Card
                  value={expStatus.counts.FAILED + expStatus.counts.TIMEOUT}
                  label="Lỗi / Timeout"
                  secondary={`Timeout: ${expStatus.counts.TIMEOUT} | Failed: ${expStatus.counts.FAILED}`}
                  badge={expStatus.counts.FAILED + expStatus.counts.TIMEOUT > 0 ? "Failed" : "Clean"}
                  badgeTone={expStatus.counts.FAILED + expStatus.counts.TIMEOUT > 0 ? "error" : "success"}
                  icon={<MdError className="w-3.5 h-3.5" />}
                />
              </div>

              <div className="m3-card space-y-4">
                <div className="flex justify-between text-xs font-bold">
                  <span>Tổng tiến độ [{selectedExpId}]</span>
                  <span>
                    {expStatus.counts.SUCCESS}/{expStatus.total} ({expStatus.completion_percent}%)
                  </span>
                </div>
                <div className="h-3 w-full rounded-full bg-m3-surfaceContainerHighest overflow-hidden">
                  <div
                    className="h-full bg-m3-primary transition-all"
                    style={{ width: `${expStatus.completion_percent}%` }}
                  />
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-2">
                  {Object.entries(expStatus.by_ide).map(([ideKey, stIde]) => (
                    <div key={ideKey} className="m3-card-elevated space-y-2 py-3 px-4">
                      <div className="flex justify-between text-sm font-bold">
                        <span className="uppercase">{ideKey}</span>
                        <span className="text-m3-primary">
                          {stIde.SUCCESS}/{stIde.total} ({stIde.completion_percent}%)
                        </span>
                      </div>
                      <div className="h-2 w-full rounded-full bg-m3-surfaceContainerLowest overflow-hidden">
                        <div className="h-full bg-m3-primary" style={{ width: `${stIde.completion_percent}%` }} />
                      </div>
                      <div className="text-[11px] text-m3-onSurfaceVariant">
                        Pending: {stIde.PENDING} | Timeout: {stIde.TIMEOUT} | Failed: {stIde.FAILED}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="m3-card space-y-4">
                <h3 className="font-bold text-base">Điều Khiển Chạy / Tiếp Tục Lô (Run / Resume Batch)</h3>
                <div className="grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
                  <div>
                    <label className="block text-xs font-bold mb-1">Lọc IDE:</label>
                    <select
                      value={batchIdeFilter}
                      onChange={(e) => setBatchIdeFilter(e.target.value)}
                      className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-sm"
                    >
                      <option value="ALL">Tất cả</option>
                      {toolEntries.map(([k]) => (
                        <option key={k} value={k}>
                          {k}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-bold mb-1">Lọc Task:</label>
                    <select
                      value={batchTaskFilter}
                      onChange={(e) => setBatchTaskFilter(e.target.value)}
                      className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-sm"
                    >
                      <option value="ALL">Tất cả</option>
                      {tasks.map((t) => (
                        <option key={t.task_id} value={t.task_id}>
                          {t.task_id}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-bold mb-1">Giới hạn lượt (--limit, 0 = tất cả):</label>
                    <input
                      type="number"
                      min={0}
                      max={144}
                      value={batchLimit}
                      onChange={(e) => setBatchLimit(Number(e.target.value))}
                      className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-sm"
                    />
                  </div>
                  <label className="flex items-center gap-2 text-xs font-bold pb-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={retryFailedChk}
                      onChange={(e) => setRetryFailedChk(e.target.checked)}
                      className="h-4 w-4 accent-m3-primary"
                    />
                    <span>Chạy lại lượt FAILED/TIMEOUT</span>
                  </label>
                </div>

                <pre className="rounded-xl bg-m3-consoleSurface px-4 py-2.5 text-xs text-m3-consoleText overflow-x-auto">
                  {cliPreview}
                </pre>

                <div className="flex flex-wrap gap-3">
                  <button
                    type="button"
                    disabled={isJobRunning || batchRunMutation.isPending}
                    onClick={() => handleStartBatch(false)}
                    className="inline-flex items-center gap-2 rounded-full bg-m3-primary px-5 py-2.5 text-sm font-bold text-m3-onPrimary disabled:opacity-40"
                  >
                    <MdRocketLaunch className="w-4 h-4" />
                    <span>Chạy / Tiếp Tục Lô (Run / Resume Batch)</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => queryClient.invalidateQueries({ queryKey: benchmarkKeys.status(selectedExpId) })}
                    className="inline-flex items-center gap-2 rounded-full border border-m3-outlineVariant px-4 py-2.5 text-sm font-bold hover:bg-m3-surfaceContainer"
                  >
                    <MdRefresh className="w-4 h-4" />
                    <span>Làm Mới Tiến Độ</span>
                  </button>
                  <button
                    type="button"
                    disabled={isJobRunning || batchRunMutation.isPending}
                    onClick={() => handleStartBatch(true)}
                    className="inline-flex items-center gap-2 rounded-full border border-m3-outlineVariant px-4 py-2.5 text-sm font-bold hover:bg-m3-surfaceContainer disabled:opacity-40"
                  >
                    <MdRestartAlt className="w-4 h-4" />
                    <span>Chạy Lại Các Lượt Lỗi</span>
                  </button>
                </div>
              </div>

              <div className="m3-card space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="font-bold text-base">Chi Tiết Ma Trận {expStatus.total} Lượt Chạy</h3>
                  <div className="flex flex-wrap gap-1.5">
                    {["PENDING", "RUNNING", "SUCCESS", "TIMEOUT", "FAILED"].map((st) => (
                      <button
                        key={st}
                        type="button"
                        onClick={() =>
                          setTblStatusFilter((prev) =>
                            prev.includes(st) ? (prev.length > 1 ? prev.filter((x) => x !== st) : prev) : [...prev, st]
                          )
                        }
                        className={`rounded-full px-2.5 py-1 text-xs font-bold border ${
                          tblStatusFilter.includes(st)
                            ? "bg-m3-primary text-m3-onPrimary border-m3-primary"
                            : "bg-m3-surfaceContainerLowest text-m3-onSurfaceVariant border-m3-outlineVariant"
                        }`}
                      >
                        {st}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="overflow-x-auto max-h-[420px]">
                  <table className="w-full text-xs text-left border-collapse">
                    <thead className="sticky top-0 bg-m3-surfaceContainer border-b border-m3-outlineVariant">
                      <tr>
                        <th className="py-2 px-3 font-bold">Mã Lần Chạy</th>
                        <th className="py-2 px-3 font-bold">Mã Ẩn Danh</th>
                        <th className="py-2 px-3 font-bold">IDE</th>
                        <th className="py-2 px-3 font-bold">Task</th>
                        <th className="py-2 px-3 font-bold">Điều Kiện</th>
                        <th className="py-2 px-3 font-bold">Trạng Thái</th>
                        <th className="py-2 px-3 font-bold">TG (s)</th>
                        <th className="py-2 px-3 font-bold">Điểm</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-m3-outlineVariant/60">
                      {matrixRuns.map((row) => (
                        <tr key={row.run_id} className="hover:bg-m3-surfaceContainer/40">
                          <td className="py-2 px-3 font-mono font-semibold text-m3-primary">
                            <Link to={`/inspect?run=${encodeURIComponent(row.run_id)}`} className="hover:underline">
                              {row.run_id}
                            </Link>
                          </td>
                          <td className="py-2 px-3 font-mono">{row.blind_code}</td>
                          <td className="py-2 px-3 uppercase font-bold">{row.ide_name}</td>
                          <td className="py-2 px-3">{row.task_id}</td>
                          <td className="py-2 px-3">{row.prompt_condition}</td>
                          <td className="py-2 px-3">
                            <M3Chip
                              label={row.status}
                              tone={
                                row.status === "SUCCESS"
                                  ? "success"
                                  : row.status === "RUNNING"
                                    ? "primary"
                                    : row.status === "PENDING"
                                      ? "neutral"
                                      : "error"
                              }
                            />
                          </td>
                          <td className="py-2 px-3">{row.duration_seconds}s</td>
                          <td className="py-2 px-3 font-bold">
                            {row.total_score !== null ? row.total_score.toFixed(2) : "—"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          )}
        </div>
      )}

      <LiveLogConsole logLines={logLines} />
    </div>
  );
};
