import { css } from "@codemirror/lang-css";
import { html } from "@codemirror/lang-html";
import { javascript } from "@codemirror/lang-javascript";
import { json } from "@codemirror/lang-json";

export function getCodeMirrorExtensions(language: string) {
  if (language === "html") return [html()];
  if (language === "css") return [css()];
  if (language === "javascript" || language === "typescript") return [javascript()];
  if (language === "json") return [json()];
  return [];
}
