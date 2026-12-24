import React from "react";
import { cn } from "../utils/cn";
import { Slot } from "@radix-ui/react-slot";
import { cva } from "class-variance-authority";

export const buttonVariants = cva(
  "min-h-[39px] rounded-[10px] font-[530] text-[13px] text-inherit px-[13px] py-0 [border:1px_solid_var(--line)] [transition:0.15s] [&:hover:not(:disabled)]:border-accent [&:hover:not(:disabled)]:text-accent aria-pressed:bg-secondary aria-pressed:text-accent aria-pressed:border-transparent flex items-center justify-center gap-[9px] cursor-pointer disabled:cursor-default disabled:opacity-55",
  {
    variants: {
      variant: {
        default:
          "primary bg-primary text-white [border:1px_solid_transparent] [box-shadow:0_2px_4px_#26136814] px-[17px] hover:brightness-110 [&:hover:not(:disabled)]:text-white [&:hover:not(:disabled)]:border-transparent",
        outline: "bg-card",
        ghost: "quiet [border:0] p-0 bg-transparent text-muted-foreground",
      },
    },
    defaultVariants: { variant: "outline" },
  },
);
export function Button({
  className,
  variant = "outline",
  asChild = false,
  ...props
}) {
  const Comp = asChild ? Slot : "button";
  return (
    <Comp
      data-slot="button"
      data-variant={variant}
      className={cn(buttonVariants({ variant }), className)}
      {...props}
    />
  );
}
