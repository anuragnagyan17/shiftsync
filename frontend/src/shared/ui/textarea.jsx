import React from "react";
import { cn } from "../utils/cn";

export function Textarea({ className, ...props }) {
  return (
    <textarea
      data-slot="textarea"
      className={cn(
        "bg-card text-inherit rounded-[10px] min-h-[39px] px-[13px] py-0 [border:1px_solid_var(--line)] text-[13px] font-[530]",
        className,
      )}
      {...props}
    />
  );
}
