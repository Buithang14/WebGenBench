import React from "react";
import { MATERIAL_ICON_PATHS, type MaterialIconName } from "./materialIconPaths";

export interface MaterialIconProps extends React.SVGProps<SVGSVGElement> {
  name: MaterialIconName;
}

/**
 * Renders an offline Material Symbols Outlined SVG icon on Google's 960x960
 * font grid (`viewBox="0 -960 960 960"`).
 */
export const MaterialIcon: React.FC<MaterialIconProps> = ({ name, ...props }) => (
  <svg
    xmlns="http://www.w3.org/2000/svg"
    viewBox="0 -960 960 960"
    fill="currentColor"
    aria-hidden="true"
    focusable="false"
    {...props}
  >
    <path d={MATERIAL_ICON_PATHS[name]} />
  </svg>
);
