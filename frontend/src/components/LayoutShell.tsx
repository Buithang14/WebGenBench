import React, { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import {
  MdAssignment,
  MdBarChart,
  MdClose,
  MdCode,
  MdDashboard,
  MdDownload,
  MdFindInPage,
  MdGavel,
  MdMenu,
  MdMonitor,
  MdRocketLaunch,
  MdTune,
} from "./icons/MaterialIcons";
import { NAV_ITEMS, type NavRouteItem } from "../constants/navigation";
import { useOverviewQuery } from "../modules/dashboard/api/overviewApi";

function renderNavIcon(iconName: NavRouteItem["iconName"]): React.ReactNode {
  const cls = "h-4 w-4 shrink-0";
  switch (iconName) {
    case "dashboard":
      return <MdDashboard className={cls} />;
    case "tasks":
      return <MdAssignment className={cls} />;
    case "experiments":
      return <MdRocketLaunch className={cls} />;
    case "inspect":
      return <MdFindInPage className={cls} />;
    case "rating":
      return <MdGavel className={cls} />;
    case "analytics":
      return <MdBarChart className={cls} />;
    case "weights":
      return <MdTune className={cls} />;
    case "export":
      return <MdDownload className={cls} />;
  }
}

export const LayoutShell: React.FC = () => {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { data: overview } = useOverviewQuery();
  const tools = overview?.tools ? Object.entries(overview.tools) : [];

  const sidebarContent = (
    <div className="flex h-full flex-col justify-between bg-m3-surfaceContainer p-4 border-r border-m3-outlineVariant">
      <div>
        <div className="flex items-center justify-between gap-3 pb-5 mb-4 border-b border-m3-outlineVariant/70">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-m3-primary text-m3-onPrimary shadow-sm">
              <MdCode className="h-5 w-5" />
            </div>
            <div>
              <div className="font-bold text-base leading-tight text-m3-onSurface">WebGenBench</div>
              <div className="text-[11px] font-semibold tracking-wider text-m3-onSurfaceVariant">
                FASTAPI + REACT M3
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            className="lg:hidden rounded-lg p-1.5 text-m3-onSurfaceVariant hover:bg-m3-surfaceContainerHigh"
          >
            <MdClose className="h-5 w-5" />
          </button>
        </div>

        <nav className="space-y-1">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-full px-3.5 py-2.5 text-sm font-semibold transition-colors ${
                  isActive
                    ? "bg-m3-primaryContainer text-m3-onPrimaryContainer"
                    : "text-m3-onSurfaceVariant hover:bg-m3-surfaceContainerHigh hover:text-m3-onSurface"
                }`
              }
            >
              {renderNavIcon(item.iconName)}
              <span className="truncate">{item.label}</span>
            </NavLink>
          ))}
        </nav>
      </div>

      <div className="mt-6 pt-4 border-t border-m3-outlineVariant/70">
        <div className="flex items-center gap-2 mb-2.5 text-xs font-bold uppercase tracking-wider text-m3-onSurfaceVariant">
          <MdMonitor className="h-4 w-4 text-m3-primary" />
          <span>Công Cụ IDE Mục Tiêu</span>
        </div>
        <div className="space-y-2">
          {tools.map(([key, t]) => (
            <div
              key={key}
              className="rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2"
            >
              <div className="text-xs font-bold text-m3-primary">{t.name}</div>
              <div className="text-[11px] text-m3-onSurfaceVariant truncate">
                {t.agent_name} ({t.fixed_model})
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-m3-surface text-m3-onSurface">
      <aside className="hidden lg:block w-72 shrink-0 sticky top-0 h-screen overflow-y-auto">
        {sidebarContent}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="w-72 h-full shadow-xl">{sidebarContent}</div>
          <div className="flex-1 bg-m3-onSurface/30" onClick={() => setMobileOpen(false)} />
        </div>
      )}

      <div className="flex-1 flex flex-col min-w-0">
        <header className="lg:hidden sticky top-0 z-30 flex items-center gap-3 bg-m3-surfaceContainer border-b border-m3-outlineVariant px-4 py-3">
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            className="rounded-lg p-1.5 hover:bg-m3-surfaceContainerHigh"
          >
            <MdMenu className="h-5 w-5" />
          </button>
          <span className="font-bold text-base">WebGenBench Control Center</span>
        </header>

        <main className="flex-1 p-5 md:p-8 max-w-[1480px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
