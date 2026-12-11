export interface RunCodeFileMeta {
  path: string;
  name: string;
  language: string;
  size_bytes: number;
  lines: number;
}

export interface RunCodeFileContent extends RunCodeFileMeta {
  content: string;
}
