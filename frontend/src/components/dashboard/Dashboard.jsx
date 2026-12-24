import { cn } from "@/shared/utils/cn";
import { toneClasses } from "@/shared/utils/tone";
import { Badge } from "../../shared/ui/badge.jsx";
import { NativeSelect } from "../../shared/ui/select.jsx";
import { Button } from "../../shared/ui/button.jsx";
import { Card } from "../../shared/ui/card.jsx";
import React from "react";
import { useState } from "react";
import {
  ArrowRight,
  CalendarClock,
  ChartPie,
  Moon,
  Sun,
  Sunset,
  UserRoundMinus,
  Users,
} from "lucide-react";
import { coverage, filterShifts } from "./coverage.js";
import { d, date, link, week, weekday } from "../../shared/workspace.jsx";
import { Avatar } from "../../shared/ui/Identity.jsx";
import { Empty, Header, Stats, Week } from "../../shared/ui/Overview.jsx";
import { pct } from "../../shared/percentage.js";
import { Generate } from "../scheduling/Generate.jsx";

const label = (s) =>
  s.start < "06" || s.start >= "22"
    ? ["Night", Moon]
    : s.start < "13"
      ? ["Morning", Sun]
      : ["Evening", Sunset];

export function Dashboard() {
  const [day, setDay] = useState(d.selected),
    [role, setRole] = useState(""),
    [gaps, setGaps] = useState(false);
  const all = filterShifts(d.shifts, "", role, false);
  const { open, filled, total } = coverage(all);
  const shown = filterShifts(all, day, "", gaps);
  const breakdown = d.days.map((v) =>
    coverage(all.filter((s) => s.date === v)),
  );
  const max = Math.max(1, ...breakdown.map((x) => x.total));
  function choose(v) {
    setDay(v);
    history.replaceState(null, "", "?day=" + (v || week));
  }
  return (
    <>
      <Header
        title="Dashboard"
        subtitle={
          "Welcome back, " +
          d.name.split(" ")[0] +
          ". Here’s your week at a glance."
        }
      >
        <Week day={day} />
        <Generate day={day} disabled={!d.shifts.length} />
      </Header>
      <Stats
        items={[
          [ChartPie, "Weekly coverage", pct(filled, total), "purple"],
          [
            Users,
            "Slots filled",
            filled + " / " + total,
            "mint",
            link("/roster/"),
          ],
          [UserRoundMinus, "Open slots", open, "peach"],
          [CalendarClock, "Pending leave", d.pending, "blue", "/leave/"],
        ]}
      />
      <div className="overview grid gap-[18px] mb-[20px] [&>.panel+.panel]:mt-0 grid-cols-[minmax(0,_1.85fr)_minmax(300px,_1fr)] max-[780.01px]:grid-cols-[minmax(0,_1fr)] max-[780.01px]:gap-[15px]">
        <Card>
          <div className="between flex items-center justify-between flex-wrap gap-[14px]">
            <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
              Weekly staffing
            </h2>
            <div className="legend [&_span:before]:content-[''] flex gap-[14px] text-[12px] text-muted-foreground [&_span::before]:inline-block [&_span::before]:w-[9px] [&_span::before]:h-[9px] [&_span::before]:rounded-[3px] [&_span::before]:mr-[6px] [&_span::before]:bg-primary [&_span+span::before]:bg-[#f5b75b]">
              <span>Filled</span>
              <span>Open</span>
            </div>
          </div>
          <div className="chart grid grid-cols-[repeat(7,_1fr)] gap-[5px] mt-[21px] [background:repeating-linear-gradient(_to_top,_transparent_0_32px,_var(--line)_32px_33px_)] [&_button]:py-[8px] [&_button]:px-0 [&_button]:bg-transparent [&_button]:[border:1px_solid_transparent] [&_button]:flex-col [&_button]:text-muted-foreground [&_button]:text-[12px] [&_button]:gap-[6px] [&_button[aria-pressed=true]]:bg-secondary [&_button[aria-pressed=true]]:text-accent [&_button_span]:font-[650] [&_button_span]:text-foreground max-[780.01px]:[&_button]:text-[11px] max-[780.01px]:gap-[1px] max-[520.01px]:[&_button]:text-[10px] [&_button_.day-number]:[font-weight:inherit] [&_button_.day-number]:text-inherit">
            {d.days.map((v, i) => {
              const x = breakdown[i];
              return (
                <Button
                  key={v}
                  onClick={() => choose(v)}
                  aria-pressed={v === day}
                  title={x.filled + " of " + x.total + " filled"}
                >
                  <span>
                    {x.filled}/{x.total}
                  </span>
                  <div className="column flex flex-col justify-end w-[50%] max-w-[42px] h-[113px] [border-radius:7px_7px_2px_2px] overflow-hidden [&_b]:[background:linear-gradient(#8676f7,_var(--primary))] [&_b]:[border-radius:5px_5px_0_0] [&_i]:bg-[#f5b75b] [&_i]:[border-radius:5px_5px_0_0]">
                    <i style={{ height: (x.open / max) * 100 + "%" }} />
                    <b style={{ height: (x.filled / max) * 100 + "%" }} />
                  </div>
                  <div>
                    {weekday(v)}{" "}
                    <span className="day-number max-[580.01px]:block">
                      {Number(v.slice(-2))}
                    </span>
                  </div>
                </Button>
              );
            })}
          </div>
        </Card>
        <Card>
          <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
            Needs attention
          </h2>
          <a
            className="no-underline task flex items-center [border:0] bg-transparent gap-[13px] justify-start text-left w-full py-[19px] px-0 text-foreground text-[14px] [border-bottom:1px_solid_var(--line)]! rounded-[0] [&>.lucide:last-child]:ml-auto [&>.lucide:last-child]:text-muted-foreground"
            href="/leave/"
          >
            <div className="tile blue grid place-items-center w-[43px] h-[43px] flex-none rounded-[13px] [&_.lucide]:w-[21px] [&_.lucide]:h-[21px] bg-info-soft text-info">
              <CalendarClock />
            </div>
            <div>
              <strong className="font-[610]">Leave requests</strong>
              <p className="text-muted-foreground text-[13px]">
                {d.pending ? d.pending + " awaiting review" : "All caught up"}
              </p>
            </div>
            <ArrowRight />
          </a>
          <Button
            className="task flex items-center [border:0] bg-transparent gap-[13px] justify-start text-left w-full py-[19px] px-0 text-foreground text-[14px] [border-bottom:1px_solid_var(--line)]! rounded-[0] [&>.lucide:last-child]:ml-auto [&>.lucide:last-child]:text-muted-foreground"
            onClick={() => {
              setGaps(true);
              choose("");
            }}
          >
            <div className="tile peach grid place-items-center w-[43px] h-[43px] flex-none rounded-[13px] [&_.lucide]:w-[21px] [&_.lucide]:h-[21px] bg-warning-soft text-warning">
              <UserRoundMinus />
            </div>
            <div>
              <strong className="font-[610]">Staffing gaps</strong>
              <p className="text-muted-foreground text-[13px]">
                {open
                  ? open + " unfilled slots"
                  : total
                    ? "All slots covered"
                    : "No slots scheduled"}
              </p>
            </div>
            <ArrowRight />
          </Button>
          <a
            className="no-underline textlink flex items-center gap-[9px] text-[13px] font-[610] text-accent mt-[18px] hover:underline"
            href={link("/insights/")}
          >
            View weekly insights <ArrowRight />
          </a>
        </Card>
      </div>
      <Card className="schedule pb-[6px] [&_:is(select,button)]:text-[12px] [&_:is(select,button)]:min-h-[34px] [&_:is(select,button)]:py-0 [&_:is(select,button)]:px-[10px] max-[780.01px]:[&_.line]:gap-[5px] max-[780.01px]:[&_:is(select,button)]:py-0 max-[780.01px]:[&_:is(select,button)]:px-[7px]">
        <div className="between flex items-center justify-between flex-wrap gap-[14px]">
          <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
            {day
              ? date(day, { weekday: "long", day: "numeric", month: "short" })
              : "Full week"}{" "}
            <em className="not-italic font-[500] ml-[5px] text-muted-foreground text-[13px]">
              {shown.length} shifts
            </em>
          </h2>
          <div className="line flex items-center gap-[9px] flex-wrap">
            <NativeSelect
              aria-label="Filter by role"
              value={role}
              onChange={(e) => setRole(e.target.value)}
            >
              <option value="">All roles</option>
              {[...new Set(d.shifts.map((s) => s.role))].map((r) => (
                <option key={r}>{r}</option>
              ))}
            </NativeSelect>
            <Button
              aria-pressed={!day}
              onClick={() => choose(day ? "" : d.selected)}
            >
              Full week
            </Button>
            <Button aria-pressed={gaps} onClick={() => setGaps(!gaps)}>
              Short-staffed only
            </Button>
          </div>
        </div>
        <div className="shiftrow labels grid items-center grid-cols-[1.05fr_0.9fr_1.65fr_0.72fr] [border-top:1px_solid_var(--line)] gap-[12px] py-[14px] px-0 [&.labels]:[border:0] [&.labels]:[margin:18px_-23px_0] [&.labels]:bg-background [&.labels]:py-[10px] [&.labels]:px-[23px] [&.labels]:text-[10px] [&>:last-child]:justify-self-end [&_.tile]:w-[36px] [&_.tile]:h-[36px] [&_.tile]:rounded-[11px] [&_p]:text-[12px] max-[780.01px]:[&.labels]:hidden max-[780.01px]:grid-cols-[1fr_auto] max-[780.01px]:mt-[10px] max-[780.01px]:gap-[10px] max-[780.01px]:[&>:nth-child(2)]:justify-self-end max-[780.01px]:[&_.stack]:hidden text-[11px] uppercase tracking-[0.08em] font-[620] text-muted-foreground">
          <span>Shift</span>
          <span>Role</span>
          <span>Assigned staff</span>
          <span>Coverage</span>
        </div>
        {shown.map((s) => {
          const [kind, Icon] = label(s);
          return (
            <div
              className="shiftrow grid items-center grid-cols-[1.05fr_0.9fr_1.65fr_0.72fr] [border-top:1px_solid_var(--line)] gap-[12px] py-[14px] px-0 text-[13px] [&.labels]:[border:0] [&.labels]:[margin:18px_-23px_0] [&.labels]:bg-background [&.labels]:py-[10px] [&.labels]:px-[23px] [&.labels]:text-[10px] [&>:last-child]:justify-self-end [&_.tile]:w-[36px] [&_.tile]:h-[36px] [&_.tile]:rounded-[11px] [&_p]:text-[12px] max-[780.01px]:[&.labels]:hidden max-[780.01px]:grid-cols-[1fr_auto] max-[780.01px]:mt-[10px] max-[780.01px]:gap-[10px] max-[780.01px]:[&>:nth-child(2)]:justify-self-end max-[780.01px]:[&_.stack]:hidden"
              key={s.id}
            >
              <div className="person flex items-center gap-[9px]">
                <div
                  className={cn(
                    "tile grid place-items-center w-[43px] h-[43px] flex-none rounded-[13px] [&_.lucide]:w-[17px] [&_.lucide]:h-[21px]",
                    toneClasses(kind),
                  )}
                >
                  <Icon />
                </div>
                <div>
                  <strong className="font-[610]">
                    {!day && date(s.date) + " · "}
                    {kind}
                  </strong>
                  <p className="text-muted-foreground text-[13px]">
                    {s.start} – {s.end}
                    {s.overnight ? " +1" : ""}
                  </p>
                </div>
              </div>
              <span>{s.role}</span>
              <div className="person flex items-center gap-[9px]">
                {s.staff.length > 0 && (
                  <div className="stack flex [&_.face]:w-[30px] [&_.face]:h-[30px] [&_.face]:[border:2px_solid_var(--paper)] [&_.face]:text-[10px] [&_.face+.face]:ml-[-7px]">
                    {s.staff.slice(0, 3).map((name, i) => (
                      <Avatar key={i} name={name} />
                    ))}
                  </div>
                )}
                {s.staff.join(", ") || "Unassigned"}
              </div>
              <Badge className={toneClasses(s.missing ? "peach" : "mint")}>
                {s.missing ? s.missing + " open" : "Covered"} · {s.staff.length}
                /{s.required}
              </Badge>
            </div>
          );
        })}
        {!shown.length && (
          <Empty>
            {!all.length
              ? "No shifts scheduled for this selection."
              : gaps
                ? "No staffing gaps in this selection."
                : "No shifts on this day."}
          </Empty>
        )}
      </Card>
    </>
  );
}
