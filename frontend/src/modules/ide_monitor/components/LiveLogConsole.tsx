import React, { useEffect, useRef } from "react";
import { MdTerminal } from "../../../components/icons/MaterialIcons";

export const LiveLogConsole: React.FC<{ logLines: string[] }> = ({ logLines }) => {
  const logBoxRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (logBoxRef.current) {
      logBoxRef.current.scrollTop = logBoxRef.current.scrollHeight;
    }
  }, [logLines]);

  return (
    <div className="m3-card space-y-3">
      <div className="flex items-center gap-2 font-bold text-base">
        <MdTerminal className="w-5 h-5 text-m3-primary" />
        <span>Nhật Ký Hoạt Động Trực Tiếp (Live Log)</span>
      </div>
      <div
        ref={logBoxRef}
        className="h-56 overflow-y-auto rounded-xl bg-m3-consoleSurface p-4 font-mono text-xs text-m3-consoleText leading-relaxed"
      >
        {logLines.length === 0 ? (
          <span className="text-m3-consoleMuted">Chưa có log mới ghi nhận...</span>
        ) : (
          logLines.map((ln, idx) => (
            <div key={idx} className="whitespace-pre-wrap break-all">
              {ln}
            </div>
          ))
        )}
      </div>
    </div>
  );
};
