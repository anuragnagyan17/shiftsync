import React from "react";
import { cn } from "../utils/cn";

export function Table({ className, ...props }) {
  return (
    <table
      data-slot="table"
      className={cn(
        "[&_tr>:first-child]:sticky [&_tr>:first-child]:left-0 [&_tr>:first-child]:bg-card [&_tr>:first-child]:text-left [&_tr>:first-child]:pr-[16px] w-full border-collapse whitespace-nowrap text-center text-[13px]",
        className,
      )}
      {...props}
    />
  );
}
