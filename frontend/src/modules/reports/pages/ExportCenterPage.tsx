import React, { useState } from "react";
import {
  MdAssignment,
  MdBarChart,
  MdCheckCircle,
  MdDataObject,
  MdDescription,
  MdDownload,
  MdTableChart,
} from "../../../components/icons/MaterialIcons";
import { M3Banner, M3Card, M3Header, M3LoadingState } from "../../../components/M3Primitives";
import {
  getCsvExportUrl,
  getJsonExportUrl,
  getMarkdownExportUrl,
  useAnalyticsExperimentsQuery,
  useAnalyticsReportQuery,
} from "../api/reportsApi";

export const ExportCenterPage: React.FC = () => {
  const [selectedExp, setSelectedExp] = useState("ALL");

  const { data: experiments = [] } = useAnalyticsExperimentsQuery();
  const { data: report, isLoading } = useAnalyticsReportQuery(selectedExp);
  const masterRows = report?.master_dataset ?? [];

  return (
    <div className="space-y-6">
      <M3Header
        title="Trung Tâm Xuất Dữ Liệu & Báo Cáo Khoa Học (Export Center)"
        subtitle="Xuất trực tiếp 4 bảng thống kê khoa học (.CSV UTF-8-SIG cho Excel), Full Traces (.JSON) và Báo cáo Markdown (.MD)"
        icon={<MdDownload className="w-8 h-8" />}
      />

      <div className="m3-card max-w-xl">
        <label className="block text-xs font-bold text-m3-onSurfaceVariant mb-1.5">
          Chọn phạm vi chiến dịch xuất báo cáo (chỉ tổng hợp lượt SUCCESS):
        </label>
        <select
          value={selectedExp}
          onChange={(e) => setSelectedExp(e.target.value)}
          className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-sm font-semibold"
        >
          <option value="ALL">Toàn bộ lượt SUCCESS trong CSDL (ALL)</option>
          {experiments.map((exp) => (
            <option key={exp} value={exp}>
              Chiến dịch: {exp}
            </option>
          ))}
        </select>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <M3Card
          value={report?.success_run_count ?? 0}
          label="Lượt SUCCESS hợp lệ"
          secondary={`Phạm vi: ${report?.experiment_id ?? selectedExp}`}
          badge="Filtered"
          icon={<MdAssignment className="w-3.5 h-3.5" />}
        />
        <M3Card
          value="4 Bảng + Master"
          label="Bộ bảng khoa học"
          secondary="Mean ± SD, Δ, 8 Tasks, IRR"
          badge="Word / Excel"
          badgeTone="success"
          icon={<MdBarChart className="w-3.5 h-3.5" />}
        />
        <M3Card
          value="UTF-8-SIG"
          label="Mã hóa tiếng Việt"
          secondary="Mở trực tiếp trên MS Excel"
          badge="Excel Ready"
          badgeTone="neutral"
          icon={<MdCheckCircle className="w-3.5 h-3.5" />}
        />
      </div>

      <div className="m3-card space-y-4">
        <div className="flex items-center gap-2 font-bold text-base">
          <MdTableChart className="w-5 h-5 text-m3-primary" />
          <span>1. Tải Trực Tiếp 4 Bảng Thống Kê Báo Cáo Khoa Học (.CSV UTF-8-SIG)</span>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {[
            { key: "table1", label: "Bảng 1: Đối sánh 3 IDE (Mean ± SD)" },
            { key: "table2", label: "Bảng 2: Text-only vs Text+Image (Δ)" },
            { key: "table3", label: "Bảng 3: Phân tích 8 bài toán (T01–T08)" },
            { key: "table4_ratings", label: "Bảng 4a: Human Ratings theo IDE" },
            { key: "table4_irr", label: "Bảng 4b: Độ đồng thuận (ICC / Kappa / Alpha)" },
            { key: "master", label: "Dữ liệu gốc đầy đủ (master_dataset.csv)", primary: true },
          ].map((item) => (
            <a
              key={item.key}
              href={getCsvExportUrl(item.key, selectedExp)}
              className={`flex items-center justify-center gap-2 rounded-xl px-4 py-3 text-sm font-bold transition-colors ${
                item.primary
                  ? "bg-m3-primary text-m3-onPrimary hover:opacity-90"
                  : "border border-m3-outlineVariant bg-m3-surfaceContainer hover:bg-m3-surfaceContainerHigh text-m3-onSurface"
              }`}
            >
              <MdDownload className="w-4 h-4 shrink-0" />
              <span>{item.label}</span>
            </a>
          ))}
        </div>
      </div>

      <div className="m3-card space-y-4">
        <div className="flex items-center gap-2 font-bold text-base">
          <MdDescription className="w-5 h-5 text-m3-primary" />
          <span>2. Xuất Hồ Sơ Truy Vết (.JSON) & Báo Cáo Tổng Hợp (.MD)</span>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <a
            href={getJsonExportUrl(selectedExp)}
            className="flex items-center justify-center gap-2 rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainer px-4 py-3 text-sm font-bold hover:bg-m3-surfaceContainerHigh"
          >
            <MdDataObject className="w-4 h-4" />
            <span>Tải Toàn Bộ Hồ Sơ Truy Vết ({report?.success_run_count ?? 0} lượt SUCCESS .JSON)</span>
          </a>
          <a
            href={getMarkdownExportUrl(selectedExp)}
            className="flex items-center justify-center gap-2 rounded-xl bg-m3-primary px-4 py-3 text-sm font-bold text-m3-onPrimary hover:opacity-90"
          >
            <MdDownload className="w-4 h-4" />
            <span>Tải Báo Cáo Tổng Hợp Chuẩn Khóa Luận (.MD)</span>
          </a>
        </div>
      </div>

      <div className="m3-card space-y-3">
        <h3 className="font-bold text-base">
          Xem Trước Bảng Dữ Liệu Gốc (master_dataset.csv — {masterRows.length} dòng)
        </h3>
        {isLoading ? (
          <M3LoadingState message="Đang tải dữ liệu..." />
        ) : masterRows.length === 0 ? (
          <M3Banner tone="warning">Chưa có lượt SUCCESS nào trong phạm vi đã chọn.</M3Banner>
        ) : (
          <div className="overflow-x-auto rounded-xl border border-m3-outlineVariant">
            <table className="w-full text-xs text-left border-collapse">
              <thead>
                <tr className="bg-m3-surfaceContainer text-m3-onSurfaceVariant border-b border-m3-outlineVariant">
                  {Object.keys(masterRows[0]).map((col) => (
                    <th key={col} className="py-2 px-3 font-bold whitespace-nowrap">
                      {col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-m3-outlineVariant/60">
                {masterRows.map((row) => (
                  <tr key={row.run_id} className="hover:bg-m3-surfaceContainer/40">
                    {Object.entries(row).map(([k, val]) => (
                      <td key={k} className="py-2 px-3 whitespace-nowrap">
                        {String(val ?? "")}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
