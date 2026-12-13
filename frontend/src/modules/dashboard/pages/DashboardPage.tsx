import React from "react";
import { Link } from "react-router-dom";
import {
  MdBarChart,
  MdCheckCircle,
  MdCode,
  MdDashboard,
  MdRocketLaunch,
  MdTrophy,
  MdTune,
} from "../../../components/icons/MaterialIcons";
import { M3Banner, M3Card, M3Chip, M3Header, M3LoadingState } from "../../../components/M3Primitives";
import { PlotlyChart } from "../../../components/PlotlyChart";
import { MD3_CHART_PALETTE, MD3_COLORS } from "../../../configs/md3Theme";
import { SCORING_METRIC_META } from "../../../constants/metrics";
import { formatDurationSeconds, formatScore } from "../../../utils/formatters";
import { useOverviewQuery } from "../api/overviewApi";

export const DashboardPage: React.FC = () => {
  const { data, isLoading, error } = useOverviewQuery();

  if (isLoading) {
    return <M3LoadingState message="Đang tải dữ liệu tổng quan..." />;
  }

  if (error || !data) {
    return <M3Banner tone="error">Không thể tải dữ liệu tổng quan: {(error as Error)?.message}</M3Banner>;
  }

  const { kpis, runs, radar_series, weights } = data;
  const categories = [
    "HTML Validity",
    "Accessibility",
    "Responsive",
    "Design Similarity",
    "Code Quality",
    "Runtime Cleanliness",
  ];

  const radarData = radar_series.map((series, idx) => {
    const vals = [
      series.values.html_validity,
      series.values.accessibility,
      series.values.responsive,
      series.values.design_similarity,
      series.values.code_quality,
      series.values.runtime_cleanliness,
    ];
    return {
      type: "scatterpolar" as const,
      r: [...vals, vals[0]],
      theta: [...categories, categories[0]],
      fill: "toself" as const,
      name: `${series.run_id} (${series.ide_name.toUpperCase()})`,
      line: { color: MD3_CHART_PALETTE[idx % MD3_CHART_PALETTE.length], width: 2.5 },
    };
  });

  return (
    <div className="space-y-6">
      <M3Header
        title="WebGenBench Control Center"
        subtitle="Tổng quan tiến độ thực nghiệm, bảng xếp hạng các lượt chạy và phân bố điểm 6 tiêu chí"
        icon={<MdDashboard className="w-8 h-8" />}
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <M3Card
          value={kpis.total_runs}
          label="Tổng lượt chạy (Runs)"
          secondary="Số lượt kiểm thử đã ghi nhận"
          badge="M3 Active"
          badgeTone="primary"
          icon={<MdRocketLaunch className="w-3.5 h-3.5" />}
        />
        <M3Card
          value={kpis.avg_score.toFixed(1)}
          label="Điểm trung bình (/100)"
          secondary="Trung bình chuẩn hóa 6 tiêu chí"
          badge={kpis.avg_score >= 70 ? "Tốt" : "Trung bình"}
          badgeTone={kpis.avg_score >= 70 ? "success" : "warning"}
          icon={<MdTrophy className="w-3.5 h-3.5" />}
        />
        <M3Card
          value={`${kpis.success_rate.toFixed(0)}%`}
          label="Tỷ lệ thành công"
          secondary={`${kpis.successful_runs}/${kpis.total_runs} lượt hoàn tất`}
          badge="Success"
          badgeTone="success"
          icon={<MdCheckCircle className="w-3.5 h-3.5" />}
        />
        <M3Card
          value={kpis.total_loc.toLocaleString("vi-VN")}
          label="Tổng dòng mã (LOC)"
          secondary="Mã nguồn HTML/CSS/JS do AI sinh"
          badge="Code"
          badgeTone="neutral"
          icon={<MdCode className="w-3.5 h-3.5" />}
        />
      </div>

      {runs.length === 0 ? (
        <M3Banner tone="info">
          Chưa có lượt chạy nào trong cơ sở dữ liệu. Hãy chuyển sang trang{" "}
          <Link to="/experiments" className="font-bold underline">
            Điều Khiển Thí Nghiệm
          </Link>{" "}
          để thực hiện lượt chạy đầu tiên!
        </M3Banner>
      ) : (
        <>
          <section className="m3-card">
            <div className="flex items-center gap-2 mb-4">
              <MdTrophy className="w-5 h-5 text-m3-primary" />
              <h2 className="text-lg font-bold">Bảng Xếp Hạng Toàn Bộ Các Lần Chạy</h2>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left border-collapse">
                <thead>
                  <tr className="bg-m3-surfaceContainer text-m3-onSurfaceVariant border-b border-m3-outlineVariant">
                    <th className="py-2.5 px-3 font-bold">Mã Run</th>
                    <th className="py-2.5 px-3 font-bold">IDE</th>
                    <th className="py-2.5 px-3 font-bold">Bài tập</th>
                    <th className="py-2.5 px-3 font-bold">Điều kiện</th>
                    <th className="py-2.5 px-3 font-bold">Điểm tổng hợp</th>
                    <th className="py-2.5 px-3 font-bold">Thời gian</th>
                    <th className="py-2.5 px-3 font-bold">Tổng LOC</th>
                    <th className="py-2.5 px-3 font-bold">Trạng thái</th>
                    <th className="py-2.5 px-3 font-bold">Thời điểm chạy</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-m3-outlineVariant/60">
                  {runs.map((r) => (
                    <tr key={r.run_id} className="hover:bg-m3-surfaceContainer/50">
                      <td className="py-2.5 px-3 font-mono font-semibold text-m3-primary">
                        <Link to={`/inspect?run=${encodeURIComponent(r.run_id)}`} className="hover:underline">
                          {r.run_id}
                        </Link>
                      </td>
                      <td className="py-2.5 px-3 uppercase font-semibold">{r.ide_name}</td>
                      <td className="py-2.5 px-3">{r.task_id}</td>
                      <td className="py-2.5 px-3">{r.prompt_condition}</td>
                      <td className="py-2.5 px-3 font-bold">
                        {r.weighted_total_score !== null ? `${formatScore(r.weighted_total_score)} đ` : "N/A"}
                      </td>
                      <td className="py-2.5 px-3">{formatDurationSeconds(r.duration_seconds)}</td>
                      <td className="py-2.5 px-3">{r.total_loc}</td>
                      <td className="py-2.5 px-3">
                        <M3Chip
                          label={r.status}
                          tone={
                            r.status === "SUCCESS"
                              ? "success"
                              : r.status === "PENDING"
                                ? "neutral"
                                : "error"
                          }
                        />
                      </td>
                      <td className="py-2.5 px-3 text-xs text-m3-onSurfaceVariant">{r.start_time ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 m3-card">
              <div className="flex items-center gap-2 mb-2">
                <MdBarChart className="w-5 h-5 text-m3-primary" />
                <h2 className="text-lg font-bold">Biểu Đồ Radar 6 Tiêu Chí Đánh Giá</h2>
              </div>
              <PlotlyChart
                data={radarData}
                height={380}
                layout={{
                  polar: {
                    radialaxis: { visible: true, range: [0, 100], gridcolor: MD3_COLORS.chartGrid },
                    angularaxis: { gridcolor: MD3_COLORS.chartGrid },
                    bgcolor: MD3_COLORS.surfaceContainer,
                  },
                  showlegend: true,
                  margin: { l: 48, r: 48, t: 24, b: 24 },
                }}
              />
            </div>

            <div className="m3-card">
              <div className="flex items-center gap-2 mb-4">
                <MdTune className="w-5 h-5 text-m3-primary" />
                <h2 className="text-base font-bold">Trọng Số Tiêu Chuẩn (100%)</h2>
              </div>
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-m3-outlineVariant text-m3-onSurfaceVariant text-left">
                    <th className="py-2 font-bold">Tiêu chí</th>
                    <th className="py-2 font-bold text-right">Tỷ lệ</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-m3-outlineVariant/60">
                  {SCORING_METRIC_META.map((item) => (
                    <tr key={item.key}>
                      <td className="py-2.5">{item.label}</td>
                      <td className="py-2.5 text-right font-bold text-m3-primary">
                        {(weights[item.key] * 100).toFixed(0)}%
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
  );
};
