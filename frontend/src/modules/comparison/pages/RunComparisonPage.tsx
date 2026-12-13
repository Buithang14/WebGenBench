import React, { Suspense, lazy, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  MdBarChart,
  MdBugReport,
  MdCode,
  MdFindInPage,
  MdMonitor,
  MdSmartphone,
  MdTablet,
  MdTrophy,
  MdVerifiedUser,
  MdVisibility,
} from "../../../components/icons/MaterialIcons";
import { M3Banner, M3Card, M3Chip, M3Header, M3LoadingState } from "../../../components/M3Primitives";
import { buildApiUrl } from "../../../configs/env";
import { SCORING_METRIC_META, SCORE_LEVEL_EXCELLENT, SCORE_LEVEL_GOOD } from "../../../constants/metrics";
import { useRunDetailQuery, useRunsListQuery } from "../api/comparisonApi";

const LazyCodeFileExplorer = lazy(() =>
  import("../../code_viewer/components/CodeFileExplorer").then((m) => ({ default: m.CodeFileExplorer }))
);

export const RunComparisonPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [ideFilter, setIdeFilter] = useState("ALL");
  const [taskFilter, setTaskFilter] = useState("ALL");
  const [activeTab, setActiveTab] = useState<"visual" | "metrics" | "code" | "runtime">("visual");
  const [viewportTab, setViewportTab] = useState<"1440" | "768" | "375" | "all" | "slider">("1440");
  const [sliderPct, setSliderPct] = useState(50);

  const { data: runs = [], isLoading: runsLoading } = useRunsListQuery();

  const allIdes = Array.from(new Set(runs.map((r) => r.ide_name))).sort();
  const allTasks = Array.from(new Set(runs.map((r) => r.task_id))).sort();
  const filteredRuns = runs.filter(
    (r) => (ideFilter === "ALL" || r.ide_name === ideFilter) && (taskFilter === "ALL" || r.task_id === taskFilter)
  );
  const effectiveRuns = filteredRuns.length > 0 ? filteredRuns : runs;

  const urlRunId = searchParams.get("run");
  const selectedRunId =
    urlRunId && effectiveRuns.some((r) => r.run_id === urlRunId)
      ? urlRunId
      : effectiveRuns[0]?.run_id ?? "";

  const { data: detail, isLoading: detailLoading } = useRunDetailQuery(selectedRunId);

  if (runsLoading) {
    return <M3LoadingState message="Đang nạp danh sách lượt chạy..." />;
  }

  if (runs.length === 0) {
    return (
      <div className="space-y-4">
        <M3Header title="Khu Vực Soi Chi Tiết Kết Quả (Run Inspector)" icon={<MdFindInPage className="w-8 h-8" />} />
        <M3Banner tone="warning">
          Chưa có lượt chạy nào trong cơ sở dữ liệu. Hãy thực hiện chạy benchmark trong trang Điều Khiển Thí Nghiệm!
        </M3Banner>
      </div>
    );
  }

  const viewportMap = new Map((detail?.screenshots ?? []).map((sc) => [sc.viewport_width, sc]));
  const sc1440 = viewportMap.get(1440);
  const sc768 = viewportMap.get(768);
  const sc375 = viewportMap.get(375);

  const allDetectedIssues: Array<{ metricLabel: string; issue: string }> = [];
  if (detail) {
    for (const meta of SCORING_METRIC_META) {
      const mData = detail.automatic_metrics[meta.key];
      for (const iss of mData?.issues ?? []) {
        allDetectedIssues.push({ metricLabel: meta.label, issue: iss });
      }
    }
  }

  return (
    <div className="space-y-6">
      <M3Header
        title="Khu Vực Soi Chi Tiết Kết Quả (Run Inspector)"
        subtitle="Đối chiếu ảnh thiết kế mẫu với 3 kích thước màn hình, soi 6 tiêu chí chấm điểm, mã nguồn và lỗi runtime"
        icon={<MdFindInPage className="w-8 h-8" />}
      />

      <div className="m3-card grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="md:col-span-2">
          <label className="block text-xs font-bold text-m3-onSurfaceVariant mb-1.5">
            Bộ lọc chọn lượt chạy (Run ID):
          </label>
          <select
            value={selectedRunId}
            onChange={(e) => setSearchParams({ run: e.target.value })}
            className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-sm font-medium focus:border-m3-primary focus:outline-none"
          >
            {effectiveRuns.map((r) => (
              <option key={r.run_id} value={r.run_id}>
                {r.run_id} — {r.ide_name.toUpperCase()} ({r.task_id})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-bold text-m3-onSurfaceVariant mb-1.5">Lọc theo IDE:</label>
          <select
            value={ideFilter}
            onChange={(e) => setIdeFilter(e.target.value)}
            className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-sm font-medium focus:border-m3-primary focus:outline-none"
          >
            <option value="ALL">Tất cả</option>
            {allIdes.map((ide) => (
              <option key={ide} value={ide}>
                {ide.toUpperCase()}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-bold text-m3-onSurfaceVariant mb-1.5">Lọc theo Bài tập:</label>
          <select
            value={taskFilter}
            onChange={(e) => setTaskFilter(e.target.value)}
            className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-sm font-medium focus:border-m3-primary focus:outline-none"
          >
            <option value="ALL">Tất cả</option>
            {allTasks.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </div>
      </div>

      {detailLoading || !detail ? (
        <M3LoadingState message="Đang nạp hồ sơ lượt chạy..." />
      ) : (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <M3Card
              value={detail.run.ide_name.toUpperCase()}
              label="Công Cụ IDE / Agent"
              secondary={detail.run.agent_name ?? "N/A"}
            />
            <M3Card
              value={detail.run.task_id}
              label="Bài Tập & Điều Kiện"
              secondary={detail.run.prompt_condition}
            />
            <M3Card
              value={`${(detail.score.weighted_total_score ?? 0).toFixed(2)} / 100`}
              label="Tổng Điểm Chuẩn Hóa"
              badge={detail.run.status}
              badgeTone={detail.run.status === "SUCCESS" ? "success" : "error"}
            />
            <M3Card
              value={`${detail.run.duration_seconds}s`}
              label="Thời Gian / Dòng Mã"
              secondary={`${detail.project.total_lines_of_code ?? 0} LOC (${detail.project.file_count ?? 0} files)`}
            />
          </div>

          <div className="m3-card-elevated flex flex-wrap items-center gap-3 text-xs md:text-sm text-m3-onSurfaceVariant">
            <MdVerifiedUser className="w-5 h-5 text-m3-primary shrink-0" />
            <span>
              <b>Mã SHA-256:</b> <code className="font-mono">{detail.project.sha256_hash || "N/A"}</code>
            </span>
            <span>|</span>
            <span>
              <b>Thời điểm:</b> <code className="font-mono">{detail.run.start_time || "N/A"}</code>
            </span>
            <span>|</span>
            <span>
              <b>Mã ẩn danh:</b> <code className="font-mono">{detail.run.blind_code || "N/A"}</code>
            </span>
          </div>

          <div className="flex flex-wrap gap-2 border-b border-m3-outlineVariant pb-2">
            {[
              { id: "visual", label: "1. So Sánh Ảnh Trực Quan", icon: MdVisibility },
              { id: "metrics", label: "2. Bảng Điểm 6 Tiêu Chí & Lỗi", icon: MdBarChart },
              { id: "code", label: "3. Trình Xem Code", icon: MdCode },
              { id: "runtime", label: "4. Nhật Ký Lỗi Runtime", icon: MdBugReport },
            ].map((t) => {
              const Icon = t.icon;
              const isAct = activeTab === t.id;
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setActiveTab(t.id as typeof activeTab)}
                  className={`flex items-center gap-2 rounded-full px-4 py-2 text-sm font-semibold transition-colors ${
                    isAct
                      ? "bg-m3-primary text-m3-onPrimary shadow-sm"
                      : "bg-m3-surfaceContainer text-m3-onSurfaceVariant hover:bg-m3-surfaceContainerHigh"
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span>{t.label}</span>
                </button>
              );
            })}
          </div>

          {activeTab === "visual" && (
            <div className="space-y-4">
              <div className="flex flex-wrap gap-2">
                {[
                  { id: "1440", label: "Desktop (1440px)" },
                  { id: "768", label: "Tablet (768px)" },
                  { id: "375", label: "Mobile (375px)" },
                  { id: "all", label: "Cả 3 Kích Thước" },
                  { id: "slider", label: "Thanh Trượt So Sánh (1440px)" },
                ].map((vp) => (
                  <button
                    key={vp.id}
                    type="button"
                    onClick={() => setViewportTab(vp.id as typeof viewportTab)}
                    className={`rounded-lg px-3 py-1.5 text-xs font-bold border ${
                      viewportTab === vp.id
                        ? "bg-m3-primaryContainer text-m3-onPrimaryContainer border-m3-primary"
                        : "bg-m3-surfaceContainerLowest text-m3-onSurfaceVariant border-m3-outlineVariant"
                    }`}
                  >
                    {vp.label}
                  </button>
                ))}
              </div>

              {viewportTab === "slider" && detail.reference_image_url && sc1440?.exists ? (
                <div className="m3-card space-y-3">
                  <div className="flex items-center justify-between text-sm font-semibold">
                    <span>Trái: Thiết kế mẫu gốc ({detail.reference_image_name})</span>
                    <span>Kéo thanh trượt: {sliderPct}%</span>
                    <span>Phải: Kết quả AI (1440px)</span>
                  </div>
                  <div className="relative w-full overflow-hidden rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest">
                    <img src={buildApiUrl(sc1440.image_url)} alt="Actual 1440px" className="w-full block" />
                    <div
                      className="absolute inset-0 overflow-hidden"
                      style={{ clipPath: `inset(0 ${100 - sliderPct}% 0 0)` }}
                    >
                      <img src={buildApiUrl(detail.reference_image_url)} alt="Ground Truth" className="w-full block" />
                    </div>
                    <div
                      className="absolute top-0 bottom-0 w-0.5 bg-m3-primary shadow"
                      style={{ left: `${sliderPct}%` }}
                    />
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={100}
                    value={sliderPct}
                    onChange={(e) => setSliderPct(Number(e.target.value))}
                    className="w-full accent-m3-primary"
                  />
                </div>
              ) : viewportTab === "all" ? (
                <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
                  <div className="m3-card space-y-2">
                    <div className="flex items-center gap-2 font-bold text-sm text-m3-primary">
                      <MdTrophy className="w-4 h-4" />
                      <span>Ground Truth</span>
                    </div>
                    {detail.reference_image_url ? (
                      <img
                        src={buildApiUrl(detail.reference_image_url)}
                        alt="Ground Truth"
                        className="w-full rounded-lg border"
                      />
                    ) : (
                      <M3Banner tone="info">Chưa có ảnh mẫu.</M3Banner>
                    )}
                  </div>
                  {[
                    { title: "Mobile (375px)", sc: sc375, icon: MdSmartphone },
                    { title: "Tablet (768px)", sc: sc768, icon: MdTablet },
                    { title: "Desktop (1440px)", sc: sc1440, icon: MdMonitor },
                  ].map((item) => {
                    const Icon = item.icon;
                    return (
                      <div key={item.title} className="m3-card space-y-2">
                        <div className="flex items-center gap-2 font-bold text-sm text-m3-primary">
                          <Icon className="w-4 h-4" />
                          <span>{item.title}</span>
                        </div>
                        {item.sc?.exists ? (
                          <img src={buildApiUrl(item.sc.image_url)} alt={item.title} className="w-full rounded-lg border" />
                        ) : (
                          <M3Banner tone="info">Chưa có ảnh chụp.</M3Banner>
                        )}
                      </div>
                    );
                  })}
                </div>
              ) : (
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  <div className="m3-card space-y-3">
                    <div className="flex items-center gap-2 font-bold text-m3-primary">
                      <MdTrophy className="w-5 h-5" />
                      <span>Bên Trái: Ảnh Thiết Kế Mẫu Gốc (Ground Truth)</span>
                    </div>
                    {detail.reference_image_url ? (
                      <img
                        src={buildApiUrl(detail.reference_image_url)}
                        alt="Ground Truth"
                        className="w-full rounded-xl border border-m3-outlineVariant"
                      />
                    ) : (
                      <M3Banner tone="info">Không tìm thấy ảnh thiết kế mẫu gốc.</M3Banner>
                    )}
                  </div>

                  <div className="m3-card space-y-3">
                    <div className="flex items-center gap-2 font-bold text-m3-primary">
                      <MdMonitor className="w-5 h-5" />
                      <span>Bên Phải: Kết Quả AI Sinh Ra ({viewportTab}px)</span>
                    </div>
                    {(() => {
                      const activeShot = viewportMap.get(Number(viewportTab));
                      if (!activeShot || !activeShot.exists) {
                        return <M3Banner tone="info">Chưa có ảnh chụp cho kích thước {viewportTab}px.</M3Banner>;
                      }
                      return (
                        <>
                          <img
                            src={buildApiUrl(activeShot.image_url)}
                            alt={`Viewport ${viewportTab}px`}
                            className="w-full rounded-xl border border-m3-outlineVariant"
                          />
                          {activeShot.has_horizontal_overflow && (
                            <M3Banner tone="error">
                              CẢNH BÁO: Bị tràn ngang trên màn hình {viewportTab}px!
                            </M3Banner>
                          )}
                        </>
                      );
                    })()}
                  </div>
                </div>
              )}
            </div>
          )}

          {activeTab === "metrics" && (
            <div className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {SCORING_METRIC_META.map((m) => {
                  const mData = detail.automatic_metrics[m.key];
                  const sc = mData?.raw_score ?? 0;
                  const issues = mData?.issues ?? [];
                  const tone = sc >= SCORE_LEVEL_EXCELLENT ? "success" : sc >= SCORE_LEVEL_GOOD ? "warning" : "error";
                  const text = sc >= SCORE_LEVEL_EXCELLENT ? "Xuất sắc" : sc >= SCORE_LEVEL_GOOD ? "Tốt" : "Cần cải thiện";
                  return (
                    <div key={m.key} className="m3-card space-y-2">
                      <div className="flex items-center justify-between gap-2">
                        <div className="font-bold text-sm">{m.label}</div>
                        <M3Chip label={text} tone={tone} />
                      </div>
                      <div className="text-3xl font-extrabold text-m3-primary">
                        {sc.toFixed(1)} <span className="text-sm font-medium text-m3-onSurfaceVariant">/ 100</span>
                      </div>
                      <div className="text-xs text-m3-onSurfaceVariant">
                        Đóng góp: <b>{(sc * m.weight).toFixed(2)}đ</b> (Trọng số: {(m.weight * 100).toFixed(0)}%)
                      </div>
                      {issues.length > 0 && (
                        <ul className="mt-2 pt-2 border-t border-m3-outlineVariant/60 text-xs text-m3-error space-y-1 list-disc list-inside">
                          {issues.map((iss, idx) => (
                            <li key={idx}>{iss}</li>
                          ))}
                        </ul>
                      )}
                    </div>
                  );
                })}
              </div>

              <div className="m3-card">
                <h3 className="font-bold text-base text-m3-error mb-3">
                  Danh Sách Toàn Bộ Lỗi Hệ Thống Bắt Được ({allDetectedIssues.length} lỗi)
                </h3>
                {allDetectedIssues.length === 0 ? (
                  <M3Banner tone="success">Tuyệt vời! Không phát hiện lỗi nào trên cả 6 tiêu chí.</M3Banner>
                ) : (
                  <table className="w-full text-sm text-left">
                    <thead>
                      <tr className="bg-m3-surfaceContainer border-b border-m3-outlineVariant">
                        <th className="py-2 px-3 font-bold">Nhóm Tiêu Chí</th>
                        <th className="py-2 px-3 font-bold">Chi Tiết Lỗi / Vi Phạm</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-m3-outlineVariant/60">
                      {allDetectedIssues.map((row, idx) => (
                        <tr key={idx}>
                          <td className="py-2 px-3 font-semibold whitespace-nowrap">{row.metricLabel}</td>
                          <td className="py-2 px-3">{row.issue}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </div>
          )}

          {activeTab === "code" && (
            <Suspense fallback={<M3LoadingState message="Đang tải trình duyệt mã nguồn..." />}>
              <LazyCodeFileExplorer runId={selectedRunId} enabled={activeTab === "code"} />
            </Suspense>
          )}

          {activeTab === "runtime" && (
            <div className="space-y-4">
              {!detail.has_render_report ? (
                <M3Banner tone="info">Chưa có báo cáo render_report.json cho lượt chạy này.</M3Banner>
              ) : (
                <>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <M3Card
                      value={detail.runtime_errors.console_errors.length}
                      label="Console Errors"
                      badge={String(detail.runtime_errors.console_errors.length)}
                      badgeTone={detail.runtime_errors.console_errors.length ? "error" : "success"}
                    />
                    <M3Card
                      value={detail.runtime_errors.page_errors.length}
                      label="Page Exceptions (JS)"
                      badge={String(detail.runtime_errors.page_errors.length)}
                      badgeTone={detail.runtime_errors.page_errors.length ? "error" : "success"}
                    />
                    <M3Card
                      value={detail.runtime_errors.failed_requests.length}
                      label="Failed Requests"
                      badge={String(detail.runtime_errors.failed_requests.length)}
                      badgeTone={detail.runtime_errors.failed_requests.length ? "error" : "success"}
                    />
                  </div>

                  {detail.runtime_errors.page_errors.length === 0 &&
                  detail.runtime_errors.console_errors.length === 0 &&
                  detail.runtime_errors.failed_requests.length === 0 ? (
                    <M3Banner tone="success">
                      Tuyệt vời! Không có bất kỳ lỗi Runtime nào được ghi nhận trong quá trình kết xuất trình duyệt.
                    </M3Banner>
                  ) : (
                    <div className="m3-card space-y-3">
                      {detail.runtime_errors.page_errors.map((err, i) => (
                        <M3Banner key={`pe-${i}`} tone="error">
                          <b>PageError:</b> {err}
                        </M3Banner>
                      ))}
                      {detail.runtime_errors.console_errors.map((err, i) => (
                        <M3Banner key={`ce-${i}`} tone="warning">
                          <b>ConsoleError:</b> {err}
                        </M3Banner>
                      ))}
                      {detail.runtime_errors.failed_requests.map((req, i) => (
                        <M3Banner key={`fr-${i}`} tone="warning">
                          <b>FailedRequest:</b> {typeof req === "string" ? req : JSON.stringify(req)}
                        </M3Banner>
                      ))}
                    </div>
                  )}
                </>
              )}
            </div>
          )}
        </>
      )}
    </div>
  );
};
