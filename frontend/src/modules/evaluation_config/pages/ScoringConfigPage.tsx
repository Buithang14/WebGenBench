import React, { useMemo, useState } from "react";
import {
  MdBarChart,
  MdCheckCircle,
  MdMonitor,
  MdRestartAlt,
  MdSave,
  MdTune,
  MdWarning,
} from "../../../components/icons/MaterialIcons";
import { M3Banner, M3Header } from "../../../components/M3Primitives";
import { SCORING_METRIC_META } from "../../../constants/metrics";
import { useDebounce } from "../../../hooks/useDebounce";
import type { ScoringWeights } from "../../../types/api";
import {
  useResetWeightsMutation,
  useSystemConfigQuery,
  useUpdateSystemConfigMutation,
  useUpdateWeightsMutation,
  useWeightsSnapshotQuery,
} from "../api/evaluationApi";

const DEFAULT_WEIGHTS: ScoringWeights = {
  html_validity: 0.15,
  accessibility: 0.2,
  responsive: 0.2,
  design_similarity: 0.25,
  code_quality: 0.1,
  runtime_cleanliness: 0.1,
};

const DEFAULT_TIMING = {
  timeout_seconds: 180,
  quiet_period_seconds: 10,
  cooldown_seconds: 10,
};

export const ScoringConfigPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState<"weights" | "system">("weights");
  const [weightsOverride, setWeightsOverride] = useState<ScoringWeights | null>(null);
  const [execOverride, setExecOverride] = useState<Record<string, string> | null>(null);
  const [timingOverride, setTimingOverride] = useState<typeof DEFAULT_TIMING | null>(null);
  const [toolsOverride, setToolsOverride] = useState<
    Record<string, { fixed_model: string; agent_name: string }> | null
  >(null);
  const [feedback, setFeedback] = useState<{ tone: "success" | "error" | "info"; text: string } | null>(null);

  const { data: weightsRes } = useWeightsSnapshotQuery();
  const { data: sysRes } = useSystemConfigQuery();
  const saveWeightsMutation = useUpdateWeightsMutation();
  const resetWeightsMutation = useResetWeightsMutation();
  const saveSysMutation = useUpdateSystemConfigMutation();

  const weightsDraft = weightsOverride ?? weightsRes?.weights ?? DEFAULT_WEIGHTS;
  const debouncedWeights = useDebounce(weightsDraft, 60);

  const baseTools = useMemo(() => {
    const tMap: Record<string, { fixed_model: string; agent_name: string }> = {};
    if (sysRes) {
      for (const [k, v] of Object.entries(sysRes.tools)) {
        tMap[k] = { fixed_model: v.fixed_model, agent_name: v.agent_name };
      }
    }
    return tMap;
  }, [sysRes]);

  const executables = execOverride ?? sysRes?.settings.executables ?? {};
  const timing = timingOverride ?? sysRes?.settings.timing ?? DEFAULT_TIMING;
  const toolsDraft = toolsOverride ?? baseTools;

  const totalWeight =
    weightsDraft.html_validity +
    weightsDraft.accessibility +
    weightsDraft.responsive +
    weightsDraft.design_similarity +
    weightsDraft.code_quality +
    weightsDraft.runtime_cleanliness;
  const isValidSum = Math.abs(totalWeight - 1.0) < 1e-4;

  const handleSaveWeights = () => {
    saveWeightsMutation.mutate(weightsDraft, {
      onSuccess: (res) => {
        setWeightsOverride(null);
        setFeedback({
          tone: "success",
          text: `Đã lưu trọng số mới và tính lại điểm thành công cho ${res.recalculated_runs} lượt chạy!`,
        });
      },
      onError: (err: Error) => setFeedback({ tone: "error", text: err.message }),
    });
  };

  const handleResetWeights = () => {
    resetWeightsMutation.mutate(undefined, {
      onSuccess: (res) => {
        setWeightsOverride(res.weights);
        setFeedback({ tone: "info", text: "Đã khôi phục trọng số mặc định chuẩn NCKH!" });
      },
      onError: (err: Error) => setFeedback({ tone: "error", text: err.message }),
    });
  };

  const handleSaveSystem = () => {
    saveSysMutation.mutate(
      { executables, timing, tools: toolsDraft },
      {
        onSuccess: () => {
          setExecOverride(null);
          setTimingOverride(null);
          setToolsOverride(null);
          setFeedback({ tone: "success", text: "Đã cập nhật toàn bộ cấu hình IDE và tham số hệ thống!" });
        },
        onError: (err: Error) => setFeedback({ tone: "error", text: err.message }),
      }
    );
  };

  return (
    <div className="space-y-6">
      <M3Header
        title="Cấu Hình Trọng Số & Hệ Thống (Settings & Scoring Config)"
        subtitle="Tinh chỉnh trọng số chấm điểm 6 tiêu chí, mô phỏng tức thì trên trình duyệt và cấu hình 3 IDE"
        icon={<MdTune className="w-8 h-8" />}
      />

      {feedback && <M3Banner tone={feedback.tone}>{feedback.text}</M3Banner>}

      <div className="flex flex-wrap gap-2 border-b border-m3-outlineVariant pb-2">
        {[
          { id: "weights", label: "1. Trọng Số Chấm Điểm 6 Tiêu Chí" },
          { id: "system", label: "2. Cấu Hình 3 IDE & Tham Số Hệ Thống" },
        ].map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setActiveTab(t.id as "weights" | "system")}
            className={`rounded-full px-4 py-2 text-sm font-semibold ${
              activeTab === t.id
                ? "bg-m3-primary text-m3-onPrimary"
                : "bg-m3-surfaceContainer text-m3-onSurfaceVariant hover:bg-m3-surfaceContainerHigh"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {activeTab === "weights" ? (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-5 m3-card space-y-4">
            <div className="m3-card-elevated flex items-center gap-2 py-3 px-4">
              <MdTune className="w-5 h-5 text-m3-primary" />
              <span className="font-bold text-m3-primary">6 Thanh Kéo (Sliders) Trọng Số</span>
            </div>

            {SCORING_METRIC_META.map((s) => (
              <div key={s.key} className="space-y-1">
                <div className="flex justify-between text-xs font-bold">
                  <span>
                    {s.label} ({s.weightHint})
                  </span>
                  <span className="text-m3-primary">{(weightsDraft[s.key] * 100).toFixed(0)}%</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={0.5}
                  step={0.05}
                  value={weightsDraft[s.key]}
                  onChange={(e) =>
                    setWeightsOverride({ ...weightsDraft, [s.key]: Number(e.target.value) })
                  }
                  className="w-full accent-m3-primary"
                />
              </div>
            ))}

            <M3Banner tone={isValidSum ? "success" : "error"}>
              {isValidSum ? (
                <>
                  Tổng trọng số chuẩn xác: <b>{(totalWeight * 100).toFixed(0)}%</b> (1.00)
                </>
              ) : (
                <>
                  Tổng trọng số hiện tại: <b>{(totalWeight * 100).toFixed(1)}%</b>. BẮT BUỘC bằng 100% (1.00) để lưu!
                </>
              )}
            </M3Banner>

            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                disabled={!isValidSum || saveWeightsMutation.isPending}
                onClick={handleSaveWeights}
                className="flex-1 inline-flex items-center justify-center gap-2 rounded-full bg-m3-primary px-4 py-2.5 text-sm font-bold text-m3-onPrimary disabled:opacity-40"
              >
                <MdSave className="w-4 h-4" />
                <span>Lưu & Tính lại điểm</span>
              </button>
              <button
                type="button"
                disabled={resetWeightsMutation.isPending}
                onClick={handleResetWeights}
                className="inline-flex items-center justify-center gap-2 rounded-full border border-m3-outlineVariant px-4 py-2.5 text-sm font-bold hover:bg-m3-surfaceContainer"
              >
                <MdRestartAlt className="w-4 h-4" />
                <span>Mặc định</span>
              </button>
            </div>
          </div>

          <div className="lg:col-span-7 m3-card space-y-4">
            <div className="m3-card-elevated flex items-center gap-2 py-3 px-4">
              <MdBarChart className="w-5 h-5 text-m3-primary" />
              <span className="font-bold text-m3-primary">Mô Phỏng Điểm Số Thời Gian Thực</span>
            </div>

            {!weightsRes || weightsRes.runs.length === 0 ? (
              <M3Banner tone="info">Chưa có lượt chạy nào để mô phỏng điểm số.</M3Banner>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left border-collapse">
                  <thead>
                    <tr className="bg-m3-surfaceContainer border-b border-m3-outlineVariant text-m3-onSurfaceVariant">
                      <th className="py-2 px-3 font-bold">Mã Lượt Chạy</th>
                      <th className="py-2 px-3 font-bold">IDE</th>
                      <th className="py-2 px-3 font-bold">Bài Tập</th>
                      <th className="py-2 px-3 font-bold">Điểm Hiện Tại</th>
                      <th className="py-2 px-3 font-bold">Điểm Mới (Mô Phỏng)</th>
                      <th className="py-2 px-3 font-bold">Chênh Lệch</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-m3-outlineVariant/60">
                    {weightsRes.runs.map((r) => {
                      const simTotal =
                        r.raw_scores.html_validity * debouncedWeights.html_validity +
                        r.raw_scores.accessibility * debouncedWeights.accessibility +
                        r.raw_scores.responsive * debouncedWeights.responsive +
                        r.raw_scores.design_similarity * debouncedWeights.design_similarity +
                        r.raw_scores.code_quality * debouncedWeights.code_quality +
                        r.raw_scores.runtime_cleanliness * debouncedWeights.runtime_cleanliness;
                      const diff = simTotal - r.current_total;
                      return (
                        <tr key={r.run_id}>
                          <td className="py-2 px-3 font-mono font-semibold text-m3-primary">{r.run_id}</td>
                          <td className="py-2 px-3 uppercase">{r.ide_name}</td>
                          <td className="py-2 px-3">{r.task_id}</td>
                          <td className="py-2 px-3">{r.current_total.toFixed(2)}đ</td>
                          <td className="py-2 px-3 font-bold">{simTotal.toFixed(2)}đ</td>
                          <td
                            className={`py-2 px-3 font-bold ${
                              diff > 0.01 ? "text-m3-success" : diff < -0.01 ? "text-m3-error" : "text-m3-onSurfaceVariant"
                            }`}
                          >
                            {diff >= 0 ? "+" : ""}
                            {diff.toFixed(2)}đ
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="m3-card space-y-6">
          <div className="flex items-center gap-2 font-bold text-base text-m3-primary">
            <MdMonitor className="w-5 h-5" />
            <span>Cấu Hình Đường Dẫn 3 IDE & Model Cố Định</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            {["cursor", "windsurf", "vscode"].map((ideKey) => {
              const exists = sysRes?.settings.executable_exists[ideKey] ?? false;
              const toolMeta = toolsDraft[ideKey] ?? { fixed_model: "", agent_name: "" };
              return (
                <div key={ideKey} className="m3-card-elevated space-y-3">
                  <div className="font-bold text-base text-m3-primary uppercase">{ideKey} IDE</div>
                  <div>
                    <label className="block text-xs font-bold mb-1">Đường dẫn thực thi (.exe):</label>
                    <input
                      value={executables[ideKey] ?? ""}
                      onChange={(e) => setExecOverride({ ...executables, [ideKey]: e.target.value })}
                      className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-xs font-mono"
                    />
                    <div
                      className={`mt-1.5 flex items-center gap-1.5 text-xs font-semibold ${
                        exists ? "text-m3-success" : "text-m3-error"
                      }`}
                    >
                      {exists ? <MdCheckCircle className="w-4 h-4" /> : <MdWarning className="w-4 h-4" />}
                      <span>{exists ? "Đã tìm thấy file .exe" : "File không tồn tại hoặc sai đường dẫn"}</span>
                    </div>
                  </div>
                  <div>
                    <label className="block text-xs font-bold mb-1">Model AI cố định:</label>
                    <input
                      value={toolMeta.fixed_model}
                      onChange={(e) =>
                        setToolsOverride({
                          ...toolsDraft,
                          [ideKey]: { ...toolMeta, fixed_model: e.target.value },
                        })
                      }
                      className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-bold mb-1">Tên Agent:</label>
                    <input
                      value={toolMeta.agent_name}
                      onChange={(e) =>
                        setToolsOverride({
                          ...toolsDraft,
                          [ideKey]: { ...toolMeta, agent_name: e.target.value },
                        })
                      }
                      className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-sm"
                    />
                  </div>
                </div>
              );
            })}
          </div>

          <div className="pt-4 border-t border-m3-outlineVariant space-y-3">
            <h3 className="font-bold text-base">Tham Số Thời Gian Chờ (Timeout & Timing)</h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs font-bold mb-1">Timeout tối đa (giây):</label>
                <input
                  type="number"
                  min={30}
                  max={600}
                  value={timing.timeout_seconds}
                  onChange={(e) => setTimingOverride({ ...timing, timeout_seconds: Number(e.target.value) })}
                  className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-bold mb-1">Quiet period (giây):</label>
                <input
                  type="number"
                  min={3}
                  max={60}
                  value={timing.quiet_period_seconds}
                  onChange={(e) => setTimingOverride({ ...timing, quiet_period_seconds: Number(e.target.value) })}
                  className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-bold mb-1">Cooldown giữa các lượt (giây):</label>
                <input
                  type="number"
                  min={0}
                  max={60}
                  value={timing.cooldown_seconds}
                  onChange={(e) => setTimingOverride({ ...timing, cooldown_seconds: Number(e.target.value) })}
                  className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-sm"
                />
              </div>
            </div>
          </div>

          <button
            type="button"
            disabled={saveSysMutation.isPending}
            onClick={handleSaveSystem}
            className="inline-flex items-center gap-2 rounded-full bg-m3-primary px-6 py-2.5 text-sm font-bold text-m3-onPrimary"
          >
            <MdSave className="w-4 h-4" />
            <span>{saveSysMutation.isPending ? "Đang lưu..." : "Lưu Cấu Hình IDE & Hệ Thống"}</span>
          </button>
        </div>
      )}
    </div>
  );
};
