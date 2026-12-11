import React from "react";
import { MdError, MdWarning, MdCheckCircle, MdInfo } from "./icons/MaterialIcons";

export type M3Tone = "primary" | "secondary" | "tertiary" | "success" | "warning" | "error" | "neutral";

export const M3Header: React.FC<{
  title: string;
  subtitle?: string;
  icon?: React.ReactNode;
}> = ({ title, subtitle, icon }) => (
  <div className="mb-6">
    <div className="flex items-center gap-3.5 py-1">
      {icon && <div className="text-m3-primary shrink-0">{icon}</div>}
      <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight text-m3-onSurface">{title}</h1>
    </div>
    {subtitle && <p className="mt-1 text-sm text-m3-onSurfaceVariant">{subtitle}</p>}
  </div>
);

export const M3Chip: React.FC<{
  label: string;
  tone?: M3Tone;
  icon?: React.ReactNode;
}> = ({ label, tone = "primary", icon }) => (
  <span className={`m3-chip m3-chip-${tone}`}>
    {icon}
    <span>{label}</span>
  </span>
);

export const M3Card: React.FC<{
  value: string | number;
  label: string;
  secondary?: string;
  badge?: string;
  badgeTone?: M3Tone;
  icon?: React.ReactNode;
}> = ({ value, label, secondary, badge, badgeTone = "primary", icon }) => (
  <div className="m3-card flex flex-col justify-between transition-shadow hover:shadow-md">
    <div className="flex items-start justify-between gap-2">
      <div className="text-2xl md:text-3xl font-extrabold text-m3-primary leading-tight">{value}</div>
      {badge && <M3Chip label={badge} tone={badgeTone} icon={icon} />}
    </div>
    <div className="mt-2 font-bold text-sm text-m3-onSurface">{label}</div>
    {secondary && <div className="mt-1 text-xs text-m3-onSurfaceVariant">{secondary}</div>}
  </div>
);

export const M3Banner: React.FC<{
  children: React.ReactNode;
  tone?: "info" | "success" | "warning" | "error";
}> = ({ children, tone = "info" }) => {
  const styles: Record<"info" | "success" | "warning" | "error", string> = {
    info: "bg-m3-secondaryContainer text-m3-onSecondaryContainer border-m3-secondary/30",
    success: "bg-m3-successContainer text-m3-onSuccessContainer border-m3-success/30",
    warning: "bg-m3-warningContainer text-m3-onWarningContainer border-m3-warning/30",
    error: "bg-m3-errorContainer text-m3-onErrorContainer border-m3-error/30",
  };
  const iconMap = {
    info: <MdInfo className="w-5 h-5 shrink-0" />,
    success: <MdCheckCircle className="w-5 h-5 shrink-0" />,
    warning: <MdWarning className="w-5 h-5 shrink-0" />,
    error: <MdError className="w-5 h-5 shrink-0" />,
  };

  return (
    <div className={`flex items-start gap-3 rounded-xl border px-4 py-3 text-sm ${styles[tone]}`}>
      <div className="mt-0.5">{iconMap[tone]}</div>
      <div className="flex-1 leading-relaxed">{children}</div>
    </div>
  );
};

export const M3LoadingState: React.FC<{ message?: string }> = ({
  message = "Đang tải dữ liệu...",
}) => <div className="py-12 text-center text-sm text-m3-onSurfaceVariant">{message}</div>;
