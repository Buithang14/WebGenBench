import React from "react";
import { MdStop } from "../../../components/icons/MaterialIcons";
import { M3Chip } from "../../../components/M3Primitives";
import type { JobStatus } from "../types/monitor";

interface ActiveJobBannerProps {
  activeJob: JobStatus;
  onCancel: () => void;
  isCancelling: boolean;
}

export const ActiveJobBanner: React.FC<ActiveJobBannerProps> = ({
  activeJob,
  onCancel,
  isCancelling,
}) => {
  const isRunning = activeJob.status === "RUNNING";
  return (
    <div className="m3-card-elevated space-y-2.5 border-m3-primary/40">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 font-bold text-sm">
          <M3Chip
            label={activeJob.status}
            tone={
              isRunning
                ? "primary"
                : activeJob.status === "COMPLETED"
                  ? "success"
                  : activeJob.status === "CANCELLED"
                    ? "warning"
                    : "error"
            }
          />
          <span>{activeJob.message}</span>
        </div>
        {isRunning && (
          <button
            type="button"
            disabled={isCancelling}
            onClick={onCancel}
            className="inline-flex items-center gap-1.5 rounded-full bg-m3-error px-3.5 py-1.5 text-xs font-bold text-m3-onPrimary"
          >
            <MdStop className="w-3.5 h-3.5" />
            <span>Hủy / Dừng An Toàn</span>
          </button>
        )}
      </div>
      <div className="h-2.5 w-full rounded-full bg-m3-surfaceContainerHighest overflow-hidden">
        <div
          className="h-full bg-m3-primary transition-all duration-300"
          style={{ width: `${activeJob.progress_percent}%` }}
        />
      </div>
    </div>
  );
};
