import { Button } from "../../shared/ui/button.jsx";
import { Card } from "../../shared/ui/card.jsx";
import React from "react";
import { hours, sum } from "../payroll/pay.js";

export function Workload({
  role,
  rows,
  change,
  daily,
  selected,
  select,
  max,
  worked,
  valid,
  payroll,
  data,
}) {
  return (
    <Card>
      <div className="between flex items-center justify-between flex-wrap gap-[14px]">
        <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
          Hours by day
        </h2>
        <small className="text-[11px] uppercase tracking-[0.08em] font-[620] text-muted-foreground">
          {role || "All roles"} · {rows.length} people
        </small>
      </div>
      <p className="text-muted-foreground text-[13px]">
        <b className="text-[#4657ce]">● Closed</b>　● Assigned　 ·　{change}
      </p>
      <div className="reportPlot grid grid-cols-[repeat(7,_minmax(0,_1fr))] my-[16px] mx-0 [background:repeating-linear-gradient(_0deg,_transparent_0_39px,_var(--line)_40px_)] [&_button]:bg-transparent [&_button]:flex-col [&_button]:[border:0] [&_button]:py-[8px] [&_button]:px-0 [&_button]:text-[clamp(10px,_1vw,_14px)] [&_button:is(:hover,[aria-pressed=true])]:bg-[#7667ff18] [&_span]:flex [&_span]:[align-items:end] [&_span]:justify-center [&_span]:gap-[3px] [&_span]:h-[124px] [&_span]:w-full [&_i]:[width:min(26%,_34px)] [&_i]:bg-primary [&_i]:[border-radius:5px_5px_0_0] [&_i+i]:bg-[#a4b2c9]">
        {daily.map((d, i) => (
          <Button
            key={d.day}
            aria-pressed={selected === i}
            onClick={() => select(i === selected ? null : i)}
            title={
              hours(d.worked) + " closed / " + hours(d.planned) + " assigned"
            }
          >
            <strong className="font-[610]">{+hours(d.worked)}</strong>
            <span>
              <i style={{ height: (d.worked / max) * 100 + "%" }} />
              <i style={{ height: (d.planned / max) * 100 + "%" }} />
            </span>
            {d.day}
          </Button>
        ))}
      </div>
      <div className="workload grid grid-cols-[34%_1fr_60px] items-center gap-[12px] mt-[19px] text-[13px] [&_div]:bg-background [&_div]:rounded-[8px] [&_i]:block [&_i]:h-[9px] [&_i]:bg-primary [&_i]:rounded-[8px] max-[520.01px]:gap-[6px] max-[520.01px]:text-[12px] p-[14px] bg-[#7869ef0d] rounded-[10px] mb-[12px] [&_b]:block [&_b]:mt-[5px] [&_b]:text-[16px]">
        <span>
          People with hours{" "}
          <b>
            {rows.filter((r) => sum(r.worked) > 0).length} / {rows.length}
          </b>
        </span>
        <span>
          Mean per person{" "}
          <b>{rows.length ? hours(worked / rows.length) + " h" : "—"}</b>
        </span>
        <span>
          Overtime share{" "}
          <b>
            {worked && valid
              ? ((100 * sum(payroll.map((p) => p.overtime))) / worked).toFixed(
                  1,
                ) + "%"
              : "—"}
          </b>
        </span>
        <span>
          Above weekly threshold{" "}
          <b>{valid ? payroll.filter((p) => p.overtime > 0).length : "—"}</b>
        </span>
      </div>
      {selected === null ? (
        <p className="text-muted-foreground text-[13px]">
          Select a day to see individual hours.{" "}
          {data.partial
            ? "Compared with sessions closed by the same time last week."
            : ""}
        </p>
      ) : (
        <div>
          <h3>
            {daily[selected].date} · {hours(daily[selected].worked)} closed /{" "}
            {hours(daily[selected].planned)} assigned
          </h3>
          {rows
            .filter((r) => r.worked[selected] || r.plan[selected])
            .map((r) => (
              <p className="text-muted-foreground text-[13px]" key={r.id}>
                {r.name} · {hours(r.worked[selected])} /{" "}
                {hours(r.plan[selected])} h
              </p>
            ))}
        </div>
      )}
    </Card>
  );
}
