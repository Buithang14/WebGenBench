import React, { Suspense, lazy } from "react";
import { oneDark } from "@codemirror/theme-one-dark";
import { getCodeMirrorExtensions } from "../utils/languageDetector";

const LazyCodeMirror = lazy(() => import("@uiw/react-codemirror"));

interface CodeMirrorPanelProps {
  value: string;
  language: string;
  height?: string;
}

export const CodeMirrorPanel: React.FC<CodeMirrorPanelProps> = ({
  value,
  language,
  height = "520px",
}) => (
  <div className="rounded-xl overflow-hidden border border-m3-outlineVariant">
    <Suspense
      fallback={
        <div className="flex h-[520px] items-center justify-center bg-m3-consoleSurface text-xs text-m3-consoleText">
          Đang nạp trình xem mã nguồn CodeMirror...
        </div>
      }
    >
      <LazyCodeMirror
        value={value}
        theme={oneDark}
        extensions={getCodeMirrorExtensions(language)}
        editable={false}
        height={height}
      />
    </Suspense>
  </div>
);
