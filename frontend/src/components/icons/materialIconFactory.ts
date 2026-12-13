import React from "react";
import { MaterialIcon } from "./MaterialIcon";
import type { MaterialIconName } from "./materialIconPaths";

export type MaterialSvgIcon = React.FC<React.SVGProps<SVGSVGElement>>;

/** Creates a typed React SVG icon component bound to a Material Symbols name. */
export function createMaterialIcon(name: MaterialIconName, displayName: string): MaterialSvgIcon {
  const IconComponent: MaterialSvgIcon = (props) =>
    React.createElement(MaterialIcon, { ...props, name });
  IconComponent.displayName = displayName;
  return IconComponent;
}
