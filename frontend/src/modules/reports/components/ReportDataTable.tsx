import React from "react";
import { M3Banner } from "../../../components/M3Primitives";

export const ReportDataTable: React.FC<{ rows: Array<Record<string, unknown>> }> = ({ rows }) => {
  if (!rows || rows.length === 0) {
    return <M3Banner tone="info">Chưa có dữ liệu cho bảng này.</M3Banner>;
  }
  const cols = Object.keys(rows[0]).filter((c) => c !== "ide_key");
  return (
    <div className="overflow-x-auto rounded-xl border border-m3-outlineVariant">
      <table className="w-full text-sm text-left border-collapse">
        <thead>
          <tr className="bg-m3-surfaceContainer text-m3-onSurfaceVariant border-b border-m3-outlineVariant">
            {cols.map((c) => (
              <th key={c} className="py-2.5 px-3 font-bold whitespace-nowrap">
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-m3-outlineVariant/60 bg-m3-surfaceContainerLowest">
          {rows.map((row, idx) => (
            <tr key={idx} className="hover:bg-m3-surfaceContainer/40">
              {cols.map((c) => (
                <td key={c} className="py-2 px-3 whitespace-nowrap">
                  {row[c] === null || row[c] === undefined ? "N/A" : String(row[c])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};
