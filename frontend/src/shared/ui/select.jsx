import React from "react";
import { cn } from "../utils/cn";

export function NativeSelect({ className, ...props }) {
  return (
    <select
      data-slot="select"
      className={cn(
        "cursor-pointer hover:enabled:border-accent hover:enabled:text-accent bg-card text-inherit rounded-[10px] min-h-[39px] px-[13px] py-0 [border:1px_solid_var(--line)] text-[13px] font-[530]",
        className,
      )}
      {...props}
    />
  );
}
