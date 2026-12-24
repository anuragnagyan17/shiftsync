import { cn } from "@/shared/utils/cn";
import { toneClasses } from "@/shared/utils/tone";
import { Badge } from "./badge.jsx";
import { Card } from "./card.jsx";
import React from "react";
import {
  ArrowUpRight,
  CalendarDays,
  Check,
  ChevronLeft,
  ChevronRight,
  Clock3,
} from "lucide-react";
import { d, date, week } from "../workspace.jsx";

export function Header({ title, subtitle, children }) {
  return (
    <header className="flex items-center justify-between flex-wrap gap-[14px] mb-[27px] [&>div:first-child>p]:mt-[5px] [&>div:first-child>p]:text-[14px]">
      <div>
        <h1 className="text-[31px] font-[710] leading-[1.23] tracking-[-0.045em] max-[520.01px]:text-[27px]">
          {title}
        </h1>
        <p className="text-muted-foreground text-[13px]">{subtitle}</p>
      </div>
      <div className="line flex items-center gap-[9px] flex-wrap">
        {children}
      </div>
    </header>
  );
}
export function Week({ day }) {
  const href = (v) =>
    "?" +
    (d.page === "dashboard" ? "day" : "week") +
    "=" +
    v +
    (d.active ? "&role=" + d.active : "");
  const [a, b] = day
    ? [d.previous, d.next].map((v) => {
        const dt = new Date(day + "T00:00:00Z");
        dt.setUTCDate(dt.getUTCDate() + (v === d.previous ? -7 : 7));
        return dt.toISOString().slice(0, 10);
      })
    : [d.previous, d.next];
  return (
    <div className="week flex items-center font-[530] text-[13px] text-inherit bg-card [border:1px_solid_var(--line)] rounded-[10px] min-h-[39px] p-0 gap-[6px] [&_a]:grid [&_a]:place-items-center [&_a]:w-[32px] [&_a]:min-h-[36px] [&_a]:text-muted-foreground [&_a:hover]:text-accent">
      <a
        className="text-inherit no-underline"
        href={href(a)}
        aria-label="Previous week"
      >
        <ChevronLeft />
      </a>
      <CalendarDays />
      {date(week)} – {date(d.days[6])} {d.days[6].slice(0, 4)}
      <a
        className="text-inherit no-underline"
        href={href(b)}
        aria-label="Next week"
      >
        <ChevronRight />
      </a>
    </div>
  );
}
export function Stats({ items }) {
  return (
    <div className="metrics grid gap-[18px] mb-[20px] grid-cols-[repeat(4,_minmax(0,_1fr))] max-[1200.01px]:gap-[10px] max-[780.01px]:grid-cols-[repeat(2,_minmax(0,_1fr))]">
      {items.map(([Icon, title, value, tone, url]) => {
        const Tag = url ? "a" : "div";
        return (
          <Card
            as={Tag}
            href={url}
            key={title}
            className="metric relative flex items-center p-[20px] gap-[14px] mt-0! [&[href]:hover]:border-accent max-[1200.01px]:p-[15px]! max-[1200.01px]:gap-[10px] max-[520.01px]:p-[13px]! max-[520.01px]:gap-[8px]"
          >
            <div
              className={cn(
                "tile grid place-items-center size-[43px] flex-none rounded-[13px] max-[1200.01px]:size-[34px] max-[520.01px]:size-[28px] max-[520.01px]:rounded-[8px]",
                toneClasses(tone),
              )}
            >
              <Icon className="size-[21px] max-[520.01px]:w-[16px]" />
            </div>
            <div>
              <p className="text-muted-foreground text-[13px] max-[1200.01px]:text-[12px]!">
                {title}
              </p>
              <strong className="font-[610] block text-[26px] leading-[1.25] tracking-[-0.045em] mt-[3px] max-[1200.01px]:text-[22px] max-[520.01px]:text-[20px]">
                {value}
              </strong>
            </div>
            {url && (
              <ArrowUpRight className="absolute top-[15px] right-[15px] text-muted-foreground w-[15px] max-[1200.01px]:hidden" />
            )}
          </Card>
        );
      })}
    </div>
  );
}
export function Status({ status }) {
  return (
    <Badge variant="status" className={toneClasses(status)}>
      {status === "approved" ? <Check /> : <Clock3 />}
      {status}
    </Badge>
  );
}
export function Empty({ children }) {
  return (
    <p className="text-[13px] empty rounded-[11px] my-[12px] mx-0 text-center text-muted-foreground bg-background p-[30px]">
      {children}
    </p>
  );
}
