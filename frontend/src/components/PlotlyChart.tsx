import React, { Suspense, lazy } from "react";
import type { Data, Layout } from "plotly.js";
import { MD3_COLORS, MD3_FONT_STACK } from "../configs/md3Theme";

const LazyPlot = lazy(() => import("react-plotly.js"));

interface PlotlyChartProps {
  data: Data[];
  layout?: Partial<Layout>;
  height?: number;
  title?: string;
}

export const PlotlyChart: React.FC<PlotlyChartProps> = ({ data, layout, height = 380, title }) => {
  const mergedLayout: Partial<Layout> = {
    paper_bgcolor: MD3_COLORS.transparent,
    plot_bgcolor: MD3_COLORS.transparent,
    autosize: true,
    height,
    font: {
      family: MD3_FONT_STACK,
      color: MD3_COLORS.onSurface,
      size: 12,
    },
    margin: { l: 48, r: 28, t: title ? 48 : 24, b: 48 },
    xaxis: {
      gridcolor: MD3_COLORS.chartGrid,
      linecolor: MD3_COLORS.outlineVariant,
      zerolinecolor: MD3_COLORS.outlineVariant,
      tickfont: { size: 11, color: MD3_COLORS.onSurfaceVariant },
      ...(layout?.xaxis ?? {}),
    },
    yaxis: {
      gridcolor: MD3_COLORS.chartGrid,
      linecolor: MD3_COLORS.outlineVariant,
      zerolinecolor: MD3_COLORS.outlineVariant,
      tickfont: { size: 11, color: MD3_COLORS.onSurfaceVariant },
      ...(layout?.yaxis ?? {}),
    },
    hoverlabel: {
      bgcolor: MD3_COLORS.tooltipSurface,
      font: { size: 12, family: MD3_FONT_STACK, color: MD3_COLORS.tooltipText },
      bordercolor: MD3_COLORS.transparent,
    },
    ...(title
      ? {
          title: {
            text: title,
            font: { size: 14, color: MD3_COLORS.onSurface },
          },
        }
      : {}),
    ...layout,
  };

  return (
    <div className="w-full overflow-hidden">
      <Suspense
        fallback={
          <div
            style={{ height: `${height}px` }}
            className="flex items-center justify-center rounded-xl bg-m3-surfaceContainer text-xs text-m3-onSurfaceVariant"
          >
            Đang nạp biểu đồ trực quan Plotly...
          </div>
        }
      >
        <LazyPlot
          data={data}
          layout={mergedLayout}
          config={{ responsive: true, displaylogo: false }}
          useResizeHandler
          style={{ width: "100%", height: `${height}px` }}
        />
      </Suspense>
    </div>
  );
};
