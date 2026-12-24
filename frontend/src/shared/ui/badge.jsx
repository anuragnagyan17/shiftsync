import React from "react";
import { cn } from "../utils/cn";
import { Slot } from "@radix-ui/react-slot";
import { cva } from "class-variance-authority";

export const badgeVariants = cva(
  "flex w-fit items-center gap-[4px] whitespace-nowrap capitalize rounded-[20px] px-[10px] py-[4px] text-[12px] font-[580]",
  {
    variants: {
      variant: { default: "pill", status: "status [&_svg]:w-[14px]" },
    },
    defaultVariants: { variant: "default" },
  },
);
export function Badge({
  asChild = false,
  variant = "default",
  className,
  ...props
}) {
  const Comp = asChild ? Slot : "span";
  return (
    <Comp
      data-slot="badge"
      className={cn(badgeVariants({ variant }), className)}
      {...props}
    />
  );
}
