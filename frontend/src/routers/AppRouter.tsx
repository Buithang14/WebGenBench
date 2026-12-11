import React, { Suspense, lazy } from "react";
import { Route, Routes } from "react-router-dom";
import { LayoutShell } from "../components/LayoutShell";
import { M3LoadingState } from "../components/M3Primitives";
import { NotFoundPage } from "../pages/NotFoundPage";

const DashboardPage = lazy(() =>
  import("../modules/dashboard/pages/DashboardPage").then((m) => ({ default: m.DashboardPage }))
);
const PromptManagerPage = lazy(() =>
  import("../modules/prompt_manager/pages/PromptManagerPage").then((m) => ({ default: m.PromptManagerPage }))
);
const BenchmarkRunPage = lazy(() =>
  import("../modules/benchmark_run/pages/BenchmarkRunPage").then((m) => ({ default: m.BenchmarkRunPage }))
);
const RunComparisonPage = lazy(() =>
  import("../modules/comparison/pages/RunComparisonPage").then((m) => ({ default: m.RunComparisonPage }))
);
const BlindRatingPage = lazy(() =>
  import("../modules/evaluation_config/pages/BlindRatingPage").then((m) => ({ default: m.BlindRatingPage }))
);
const AnalyticsPage = lazy(() =>
  import("../modules/reports/pages/AnalyticsPage").then((m) => ({ default: m.AnalyticsPage }))
);
const ScoringConfigPage = lazy(() =>
  import("../modules/evaluation_config/pages/ScoringConfigPage").then((m) => ({ default: m.ScoringConfigPage }))
);
const ExportCenterPage = lazy(() =>
  import("../modules/reports/pages/ExportCenterPage").then((m) => ({ default: m.ExportCenterPage }))
);

function withRouteSuspense(element: React.ReactNode): React.ReactNode {
  return (
    <Suspense fallback={<M3LoadingState message="Đang nạp phân hệ giao diện..." />}>{element}</Suspense>
  );
}

export const AppRouter: React.FC = () => (
  <Routes>
    <Route element={<LayoutShell />}>
      <Route path="/" element={withRouteSuspense(<DashboardPage />)} />
      <Route path="/tasks" element={withRouteSuspense(<PromptManagerPage />)} />
      <Route path="/experiments" element={withRouteSuspense(<BenchmarkRunPage />)} />
      <Route path="/inspect" element={withRouteSuspense(<RunComparisonPage />)} />
      <Route path="/rating" element={withRouteSuspense(<BlindRatingPage />)} />
      <Route path="/analytics" element={withRouteSuspense(<AnalyticsPage />)} />
      <Route path="/weights" element={withRouteSuspense(<ScoringConfigPage />)} />
      <Route path="/export" element={withRouteSuspense(<ExportCenterPage />)} />
      <Route path="*" element={<NotFoundPage />} />
    </Route>
  </Routes>
);
