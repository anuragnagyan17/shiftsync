import React from "react";
import { cn } from "../utils/cn";

export function Card({ as: Comp = "section", className, ...props }) {
  return (
    <Comp
      data-slot="card"
      className={cn(
        "panel [.panel+&]:mt-[18px] max-[780.01px]:p-[16px] bg-card min-w-0 rounded-[var(--radius)] [border:1px_solid_var(--line)] px-[23px] py-[21px] [box-shadow:0_2px_4px_#25325c04,0_5px_18px_#25325c03]",
        className,
      )}
      {...props}
    />
  );
}
