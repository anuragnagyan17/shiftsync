import { cn } from "@/shared/utils/cn";
import { toneClasses } from "@/shared/utils/tone";
import React from "react";

export function Brand() {
  return (
    <a
      className="text-inherit no-underline logo flex items-center font-[750] text-[22px] tracking-[-0.05em] gap-[10px]"
      href="/"
    >
      <svg width="35" height="35" viewBox="0 0 36 36" fill="none">
        <rect width="36" height="36" rx="11" fill="var(--primary)" />
        <path
          d="M10 12h15l-5-5M26 24H11l5 5M12 18h12"
          stroke="white"
          strokeWidth="3"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      ShiftSync
    </a>
  );
}
export function Avatar({ name }) {
  return (
    <i
      className={cn(
        "face grid place-items-center flex-none h-[34px] w-[34px] text-[12px] rounded-[50%] font-[640] not-italic",
        toneClasses("c" + (name.charCodeAt(0) % 5)),
      )}
      title={name}
    >
      {name
        .trim()
        .split(/\s+/)
        .slice(0, 2)
        .map((w) => w[0])
        .join("")
        .toUpperCase()}
    </i>
  );
}
