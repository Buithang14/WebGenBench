import React, { useMemo, useState } from "react";
import { MdBarChart, MdDownload, MdGavel, MdTableView } from "../../../components/icons/MaterialIcons";
import { M3Banner, M3Card, M3Header, M3LoadingState } from "../../../components/M3Primitives";
import { PlotlyChart } from "../../../components/PlotlyChart";
import { MD3_CHART_PALETTE, MD3_COLORS } from "../../../configs/md3Theme";
import { getCsvExportUrl, useAnalyticsExperimentsQuery, useAnalyticsReportQuery } from "../api/reportsApi";
import { ReportDataTable } from "../components/ReportDataTable";

export const AnalyticsPage: React.FC = () => {
  const [selectedExp, setSelectedExp] = useState("ALL");
  const [activeTab, setActiveTab] = useState<
    "reports" | "agreement" | "overview" | "boxplot" | "condition" | "metrics"
  >("reports");
  const [selectedIdes, setSelectedIdes] = useState<string[]>([]);
  const [selectedTasks, setSelectedTasks] = useState<string[]>([]);
  const [selectedConds, setSelectedConds] = useState<string[]>([]);

  const { data: experiments = [] } = useAnalyticsExperimentsQuery();
  const { data: report, isLoading, error } = useAnalyticsReportQuery(selectedExp);

  const masterRows = useMemo(() => report?.master_dataset ?? [], [report]);
  const allIdes = useMemo(() => Array.from(new Set(masterRows.map((r) => r.ide_name))).sort(), [masterRows]);
  const allTasks = useMemo(() => Array.from(new Set(masterRows.map((r) => r.task_id))).sort(), [masterRows]);
  const allConds = useMemo(
    () => Array.from(new Set(masterRows.map((r) => r.prompt_condition))).sort(),
    [masterRows]
  );

  const activeIdeSet = selectedIdes.length > 0 ? selectedIdes : allIdes;
  const activeTaskSet = selectedTasks.length > 0 ? selectedTasks : allTasks;
  const activeCondSet = selectedConds.length > 0 ? selectedConds : allConds;

  const filteredRows = useMemo(
    () =>
      masterRows.filter(
        (r) =>
          activeIdeSet.includes(r.ide_name) &&
          activeTaskSet.includes(r.task_id) &&
          activeCondSet.includes(r.prompt_condition)
      ),
    [masterRows, activeIdeSet, activeTaskSet, activeCondSet]
  );

  const toggleItem = (list: string[], full: string[], item: string, setter: (v: string[]) => void) => {
    const base = list.length > 0 ? list : full;
    if (base.includes(item)) {
      const next = base.filter((x) => x !== item);
      setter(next.length > 0 ? next : [item]);
    } else {
      setter([...base, item]);
    }
  };

  if (isLoading) {
    return <M3LoadingState message="Đang tổng hợp báo cáo thống kê..." />;
  }

  if (error || !report) {
    return <M3Banner tone="error">Lỗi tải dữ liệu phân tích: {(error as Error)?.message}</M3Banner>;
  }

  const agr = report.agreement_summary;
  const ideGroups = Array.from(new Set(filteredRows.map((r) => r.ide_label)));
  const meanByIde = ideGroups.map((ide) => {
    const sub = filteredRows.filter((r) => r.ide_label === ide);
    return {
      ide,
      score: sub.reduce((s, r) => s + r.weighted_total_score, 0) / Math.max(sub.length, 1),
      duration: sub.reduce((s, r) => s + r.duration_seconds, 0) / Math.max(sub.length, 1),
    };
  });

  const metricKeys: Array<{ field: keyof (typeof filteredRows)[0]; label: string }> = [
    { field: "html_validity_score", label: "HTML Validity" },
    { field: "accessibility_score", label: "Accessibility" },
    { field: "responsive_score", label: "Responsive" },
    { field: "design_similarity_score", label: "Design Similarity" },
    { field: "code_quality_score", label: "Code Quality" },
    { field: "runtime_cleanliness_score", label: "Runtime Cleanliness" },
  ];

  return (
    <div className="space-y-6">
      <M3Header
        title="Phân Tích & So Sánh Nghiên Cứu (Analytics & Scientific Reports)"
        subtitle="Tổng hợp 4 bảng thống kê chuẩn khóa luận (Mean ± SD), độ đồng thuận liên đánh giá và biểu đồ đa chiều"
        icon={<MdBarChart className="w-8 h-8" />}
      />

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-4 items-center">
        <div className="lg:col-span-2 m3-card">
          <label className="block text-xs font-bold text-m3-onSurfaceVariant mb-1.5">
            Phạm vi chiến dịch phân tích (chỉ tính SUCCESS):
          </label>
          <select
            value={selectedExp}
            onChange={(e) => setSelectedExp(e.target.value)}
            className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-sm font-semibold"
          >
            <option value="ALL">Tất cả lượt SUCCESS trong CSDL (ALL)</option>
            {experiments.map((exp) => (
              <option key={exp} value={exp}>
                Chiến dịch: {exp}
              </option>
            ))}
          </select>
        </div>

        <div className="lg:col-span-3">
          <M3Banner tone="info">
            Đang phân tích <b>{report.success_run_count} lượt SUCCESS</b> thuộc phạm vi <b>{report.experiment_id}</b>{" "}
            (tự động loại trừ các lượt PENDING / FAILED / TIMEOUT).
          </M3Banner>
        </div>
      </div>

      {masterRows.length > 0 && (
        <div className="m3-card-elevated flex flex-wrap gap-6 text-xs">
          <div>
            <div className="font-bold text-m3-onSurfaceVariant mb-1.5">Lọc IDE:</div>
            <div className="flex flex-wrap gap-1.5">
              {allIdes.map((ide) => (
                <button
                  key={ide}
                  type="button"
                  onClick={() => toggleItem(selectedIdes, allIdes, ide, setSelectedIdes)}
                  className={`px-2.5 py-1 rounded-full font-bold border ${
                    activeIdeSet.includes(ide)
                      ? "bg-m3-primary text-m3-onPrimary border-m3-primary"
                      : "bg-m3-surfaceContainerLowest text-m3-onSurfaceVariant border-m3-outlineVariant"
                  }`}
                >
                  {ide.toUpperCase()}
                </button>
              ))}
            </div>
          </div>

          <div>
            <div className="font-bold text-m3-onSurfaceVariant mb-1.5">Lọc Điều kiện:</div>
            <div className="flex flex-wrap gap-1.5">
              {allConds.map((cond) => (
                <button
                  key={cond}
                  type="button"
                  onClick={() => toggleItem(selectedConds, allConds, cond, setSelectedConds)}
                  className={`px-2.5 py-1 rounded-full font-bold border ${
                    activeCondSet.includes(cond)
                      ? "bg-m3-primary text-m3-onPrimary border-m3-primary"
                      : "bg-m3-surfaceContainerLowest text-m3-onSurfaceVariant border-m3-outlineVariant"
                  }`}
                >
                  {cond}
                </button>
              ))}
            </div>
          </div>

          <div>
            <div className="font-bold text-m3-onSurfaceVariant mb-1.5">Lọc Bài tập:</div>
            <div className="flex flex-wrap gap-1.5">
              {allTasks.map((t) => (
                <button
                  key={t}
                  type="button"
                  onClick={() => toggleItem(selectedTasks, allTasks, t, setSelectedTasks)}
                  className={`px-2.5 py-1 rounded-full font-bold border ${
                    activeTaskSet.includes(t)
                      ? "bg-m3-primary text-m3-onPrimary border-m3-primary"
                      : "bg-m3-surfaceContainerLowest text-m3-onSurfaceVariant border-m3-outlineVariant"
                  }`}
                >
                  {t}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      <div className="flex flex-wrap gap-2 border-b border-m3-outlineVariant pb-2">
        {[
          { id: "reports", label: "4 Bảng Báo Cáo (Mean ± SD)" },
          { id: "agreement", label: "Độ Đồng Thuận Chuyên Gia" },
          { id: "overview", label: "So Sánh 3 IDE" },
          { id: "boxplot", label: "Phân Phối Boxplot" },
          { id: "condition", label: "Chữ vs Chữ+Ảnh" },
          { id: "metrics", label: "Chi Tiết 6 Tiêu Chí" },
        ].map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setActiveTab(t.id as typeof activeTab)}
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

      {activeTab === "reports" && (
        <div className="space-y-6">
          {[
            {
              title: "Bảng 1 — Đối sánh tổng hợp 3 công cụ IDE (Mean ± SD)",
              rows: report.table1_ide_comparison,
              csvKey: "table1",
              btnLabel: "Tải Bảng 1 (.CSV UTF-8-SIG)",
            },
            {
              title: "Bảng 2 — So sánh tác động của điều kiện Prompt (text_only vs text_image & Delta Δ)",
              rows: report.table2_condition_comparison,
              csvKey: "table2",
              btnLabel: "Tải Bảng 2 (.CSV UTF-8-SIG)",
            },
            {
              title: "Bảng 3 — Phân tích theo 8 bài toán (T01 → T08)",
              rows: report.table3_task_breakdown,
              csvKey: "table3",
              btnLabel: "Tải Bảng 3 (.CSV UTF-8-SIG)",
            },
            {
              title: "Bảng 4 — Tổng hợp đánh giá định tính của con người (Human Ratings theo IDE)",
              rows: report.table4_human_ratings,
              csvKey: "table4_ratings",
              btnLabel: "Tải Bảng 4 Human Ratings (.CSV)",
            },
          ].map((sec) => (
            <div key={sec.csvKey} className="m3-card space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2 font-bold text-base">
                  <MdTableView className="w-5 h-5 text-m3-primary" />
                  <span>{sec.title}</span>
                </div>
                <a
                  href={getCsvExportUrl(sec.csvKey, selectedExp)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-m3-outlineVariant px-3 py-1.5 text-xs font-bold hover:bg-m3-surfaceContainer"
                >
                  <MdDownload className="w-3.5 h-3.5" />
                  <span>{sec.btnLabel}</span>
                </a>
              </div>
              <ReportDataTable rows={sec.rows} />
            </div>
          ))}
        </div>
      )}

      {activeTab === "agreement" && (
        <div className="space-y-6">
          <M3Banner tone={agr.status === "SUCCESS" ? "success" : "info"}>{agr.message}</M3Banner>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <M3Card
              value={agr.overall_icc !== null ? agr.overall_icc.toFixed(4) : "N/A"}
              label="ICC(2,1)"
              secondary="Intraclass Correlation"
              badge={agr.agreement_level}
              icon={<MdGavel className="w-3.5 h-3.5" />}
            />
            <M3Card
              value={agr.overall_weighted_kappa !== null ? agr.overall_weighted_kappa.toFixed(4) : "N/A"}
              label="Weighted Cohen's Kappa"
              secondary="Quadratic Weights"
              badge="Pairwise"
              badgeTone="secondary"
            />
            <M3Card
              value={agr.overall_krippendorff_alpha !== null ? agr.overall_krippendorff_alpha.toFixed(4) : "N/A"}
              label="Krippendorff's Alpha"
              secondary="Interval / Multi-rater"
              badge="Alpha"
              badgeTone="success"
            />
            <M3Card
              value={`${agr.exact_agreement_pct.toFixed(1)}% / ${agr.within_one_point_pct.toFixed(1)}%`}
              label="Exact / Within-1 (%)"
              secondary={`SD giữa người chấm: ${agr.inter_rater_std.toFixed(3)}`}
              badge={`${agr.total_raters} Raters`}
              badgeTone="neutral"
            />
          </div>

          <div className="m3-card space-y-3">
            <div className="flex justify-between items-center">
              <h3 className="font-bold text-base">Chi tiết độ đồng thuận theo từng tiêu chí định tính</h3>
              <a
                href={getCsvExportUrl("table4_irr", selectedExp)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-m3-outlineVariant px-3 py-1.5 text-xs font-bold hover:bg-m3-surfaceContainer"
              >
                <MdDownload className="w-3.5 h-3.5" />
                <span>Tải Bảng IRR (.CSV)</span>
              </a>
            </div>
            <ReportDataTable rows={report.table4_inter_rater_agreement} />
          </div>
        </div>
      )}

      {activeTab === "overview" && (
        <div className="space-y-6">
          {filteredRows.length === 0 ? (
            <M3Banner tone="info">Chưa có lượt SUCCESS nào khớp bộ lọc để vẽ biểu đồ.</M3Banner>
          ) : (
            <>
              <div className="m3-card">
                <PlotlyChart
                  title="Tổng Điểm Chuẩn Hóa Theo Lượt Chạy (0 - 100 Điểm)"
                  height={380}
                  data={[
                    {
                      type: "bar",
                      x: filteredRows.map((r) => r.run_id),
                      y: filteredRows.map((r) => r.weighted_total_score),
                      text: filteredRows.map((r) => `${r.weighted_total_score.toFixed(2)}đ`),
                      textposition: "outside",
                      marker: { color: MD3_COLORS.primary },
                    },
                  ]}
                  layout={{ yaxis: { range: [0, 110], gridcolor: MD3_COLORS.chartGrid } }}
                />
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className="m3-card">
                  <PlotlyChart
                    title="Điểm Trung Bình Theo Từng IDE"
                    height={350}
                    data={[
                      {
                        type: "bar",
                        x: meanByIde.map((d) => d.ide),
                        y: meanByIde.map((d) => d.score),
                        text: meanByIde.map((d) => `${d.score.toFixed(2)}đ`),
                        textposition: "outside",
                        marker: { color: MD3_CHART_PALETTE.slice(0, meanByIde.length) },
                      },
                    ]}
                    layout={{ yaxis: { range: [0, 110], gridcolor: MD3_COLORS.chartGrid } }}
                  />
                </div>
                <div className="m3-card">
                  <PlotlyChart
                    title="Thời Gian Sinh Code Trung Bình (Giây)"
                    height={350}
                    data={[
                      {
                        type: "bar",
                        x: meanByIde.map((d) => d.ide),
                        y: meanByIde.map((d) => d.duration),
                        text: meanByIde.map((d) => `${d.duration.toFixed(1)}s`),
                        textposition: "outside",
                        marker: { color: MD3_CHART_PALETTE.slice(0, meanByIde.length) },
                      },
                    ]}
                  />
                </div>
              </div>
            </>
          )}
        </div>
      )}

      {activeTab === "boxplot" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {filteredRows.length === 0 ? (
            <div className="lg:col-span-2">
              <M3Banner tone="info">Chưa có lượt SUCCESS nào khớp bộ lọc để vẽ Boxplot.</M3Banner>
            </div>
          ) : (
            <>
              <div className="m3-card">
                <PlotlyChart
                  title="Phân Bố Điểm Tổng Theo Từng IDE"
                  height={400}
                  data={ideGroups.map((ide, idx) => ({
                    type: "box",
                    name: ide,
                    y: filteredRows.filter((r) => r.ide_label === ide).map((r) => r.weighted_total_score),
                    boxpoints: "all",
                    marker: { color: MD3_CHART_PALETTE[idx % MD3_CHART_PALETTE.length] },
                  }))}
                  layout={{ yaxis: { range: [0, 105], gridcolor: MD3_COLORS.chartGrid } }}
                />
              </div>
              <div className="m3-card">
                <PlotlyChart
                  title="Phân Bố Thời Gian Thực Thi Theo Từng IDE"
                  height={400}
                  data={ideGroups.map((ide, idx) => ({
                    type: "box",
                    name: ide,
                    y: filteredRows.filter((r) => r.ide_label === ide).map((r) => r.duration_seconds),
                    boxpoints: "all",
                    marker: { color: MD3_CHART_PALETTE[idx % MD3_CHART_PALETTE.length] },
                  }))}
                />
              </div>
            </>
          )}
        </div>
      )}

      {activeTab === "condition" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {filteredRows.length === 0 ? (
            <div className="lg:col-span-2">
              <M3Banner tone="info">Chưa có lượt SUCCESS nào khớp bộ lọc.</M3Banner>
            </div>
          ) : (
            [
              { title: "Điểm Tổng Hợp: Prompt Chữ vs Prompt + Ảnh", field: "weighted_total_score" as const },
              { title: "Design Similarity: Text vs Text+Image", field: "design_similarity_score" as const },
            ].map((cfg) => (
              <div key={cfg.field} className="m3-card">
                <PlotlyChart
                  title={cfg.title}
                  height={380}
                  data={["text_only", "text_image"].map((cond, idx) => ({
                    type: "bar",
                    name: cond,
                    x: ideGroups,
                    y: ideGroups.map((ide) => {
                      const sub = filteredRows.filter((r) => r.ide_label === ide && r.prompt_condition === cond);
                      return sub.length > 0 ? sub.reduce((s, r) => s + r[cfg.field], 0) / sub.length : 0;
                    }),
                    marker: { color: idx === 0 ? MD3_COLORS.primary : MD3_COLORS.tertiary },
                  }))}
                  layout={{ barmode: "group", yaxis: { range: [0, 110], gridcolor: MD3_COLORS.chartGrid } }}
                />
              </div>
            ))
          )}
        </div>
      )}

      {activeTab === "metrics" && (
        <div className="m3-card">
          {filteredRows.length === 0 ? (
            <M3Banner tone="info">Chưa có lượt SUCCESS nào khớp bộ lọc.</M3Banner>
          ) : (
            <PlotlyChart
              title="Điểm Số Trung Bình 6 Tiêu Chí Đo Lường"
              height={420}
              data={ideGroups.map((ide, idx) => ({
                type: "bar",
                name: ide,
                x: metricKeys.map((m) => m.label),
                y: metricKeys.map((m) => {
                  const sub = filteredRows.filter((r) => r.ide_label === ide);
                  return sub.length > 0 ? sub.reduce((s, r) => s + Number(r[m.field]), 0) / sub.length : 0;
                }),
                marker: { color: MD3_CHART_PALETTE[idx % MD3_CHART_PALETTE.length] },
              }))}
              layout={{ barmode: "group", yaxis: { range: [0, 110], gridcolor: MD3_COLORS.chartGrid } }}
            />
          )}
        </div>
      )}

      <div className="m3-card space-y-3">
        <h3 className="font-bold text-base">Bảng Dữ Liệu Chi Tiết Các Lượt Chạy SUCCESS ({filteredRows.length})</h3>
        <ReportDataTable rows={filteredRows as unknown as Array<Record<string, unknown>>} />
      </div>
    </div>
  );
};
