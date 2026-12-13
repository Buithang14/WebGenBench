import React, { useState } from "react";
import { MdCheck, MdContentCopy, MdDownload } from "../../../components/icons/MaterialIcons";
import { M3Banner } from "../../../components/M3Primitives";
import { API_ENDPOINTS } from "../../../configs/endpoints";
import { buildApiUrl } from "../../../configs/env";
import { useRunFileContentQuery, useRunFilesQuery } from "../api/codeViewerApi";
import { CodeMirrorPanel } from "./CodeMirrorPanel";

interface CodeFileExplorerProps {
  runId: string;
  enabled: boolean;
}

export const CodeFileExplorer: React.FC<CodeFileExplorerProps> = ({ runId, enabled }) => {
  const [selection, setSelection] = useState<{ runId: string; path: string } | null>(null);
  const [copied, setCopied] = useState(false);

  const { data: files = [] } = useRunFilesQuery(runId, enabled);
  const activeFilePath =
    selection && selection.runId === runId && files.some((f) => f.path === selection.path)
      ? selection.path
      : files[0]?.path ?? "";

  const { data: fileContent } = useRunFileContentQuery(runId, activeFilePath, enabled);

  const handleCopyCode = async () => {
    if (!fileContent?.content) return;
    await navigator.clipboard.writeText(fileContent.content);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1800);
  };

  if (files.length === 0) {
    return <M3Banner tone="info">Không tìm thấy tệp mã nguồn nào trong thư mục project.</M3Banner>;
  }

  return (
    <div className="m3-card space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {files.map((f) => (
            <button
              key={f.path}
              type="button"
              onClick={() => setSelection({ runId, path: f.path })}
              className={`rounded-lg px-3 py-1.5 text-xs font-bold border ${
                activeFilePath === f.path
                  ? "bg-m3-primary text-m3-onPrimary border-m3-primary"
                  : "bg-m3-surfaceContainer text-m3-onSurface border-m3-outlineVariant"
              }`}
            >
              {f.path} ({f.lines} dòng)
            </button>
          ))}
        </div>

        {fileContent && (
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleCopyCode}
              className="inline-flex items-center gap-1.5 rounded-lg border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-1.5 text-xs font-semibold hover:bg-m3-surfaceContainer"
            >
              {copied ? <MdCheck className="w-3.5 h-3.5 text-m3-success" /> : <MdContentCopy className="w-3.5 h-3.5" />}
              <span>{copied ? "Đã chép" : "Copy"}</span>
            </button>
            <a
              href={buildApiUrl(`${API_ENDPOINTS.RUN_FILE_CONTENT(runId, activeFilePath)}?download=true`)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-m3-primary px-3 py-1.5 text-xs font-semibold text-m3-onPrimary hover:opacity-90"
            >
              <MdDownload className="w-3.5 h-3.5" />
              <span>Tải {fileContent.name}</span>
            </a>
          </div>
        )}
      </div>

      {fileContent && <CodeMirrorPanel value={fileContent.content} language={fileContent.language} />}
    </div>
  );
};
