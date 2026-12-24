import React from "react";
import { Scale } from "lucide-react";

export function Comparison({ data }) {
  const { greedy: g, optimized: o } = data;
  const result =
    o.filled > g.filled
      ? "OR-Tools covers " + (o.filled - g.filled) + " more slot(s)."
      : o.penalty < g.penalty
        ? "OR-Tools improves workload balance at the same coverage."
        : o.status.startsWith("Greedy fallback")
          ? "The baseline was retained."
          : "Both schedules have the same coverage and balance score.";
  const rows = [
    ["Slots filled", "filled", (v) => v + " / " + g.total],
    ["Hours gap", "hours_gap", (v) => v + " h"],
    ["Night shift gap", "nights_gap", String],
    ["Weekend shift gap", "weekend_gap", String],
    ["Balance penalty", "penalty", String],
    [
      "Compute time",
      "runtime_ms",
      (v) => (v >= 1000 ? (v / 1000).toFixed(2) + " s" : v + " ms"),
    ],
  ];
  return (
    <>
      <div className="comparison grid grid-cols-[1.4fr_1fr_1fr] [border:1px_solid_var(--line)] rounded-[13px] overflow-hidden text-[13px] [&>*]:text-right [&>*]:[border-bottom:1px_solid_var(--line)] [&>*]:py-[8px] [&>*]:px-[12px] [&>*:nth-child(-n+3)]:bg-background [&>*:nth-child(-n+3)]:text-muted-foreground [&>*:nth-child(-n+3)]:font-[610] [&>*:nth-last-child(-n+3)]:[border:none] [&_span]:text-left max-[550.01px]:[&>*]:text-[12px] max-[550.01px]:[&>*]:py-[7px] max-[550.01px]:[&>*]:px-[6px]">
        <span>Weekly results</span>
        <b>Greedy</b>
        <b>OR-Tools</b>
        {rows.map(([label, key, show]) => (
          <React.Fragment key={key}>
            <span>{label}</span>
            {[g, o].map((m, i) => {
              const diff =
                (m[key] - [o, g][i][key]) * (key === "filled" ? 1 : -1);
              return (
                <strong
                  key={i}
                  className={
                    diff > 0
                      ? "font-[610] better bg-success-soft text-success"
                      : "font-[610]"
                  }
                >
                  {show(m[key])}
                </strong>
              );
            })}
          </React.Fragment>
        ))}
      </div>
      <div className="verdict flex gap-[10px] items-center text-[13px] my-[14px] mx-0 bg-secondary p-[13px] rounded-[12px] text-accent">
        <Scale />
        <div>
          <strong className="font-[610]">{result}</strong>
          <p className="text-muted-foreground text-[13px]">
            CP-SAT · {o.status}
          </p>
        </div>
      </div>
      <details className="py-[16px] px-0 [border-bottom:1px_solid_var(--line)]">
        <summary className="cursor-pointer font-[610]">
          How to read the comparison
        </summary>
        <p className="text-muted-foreground text-[13px]">
          Coverage comes first. Each gap adds the difference between the highest
          and lowest workloads within each job title. Smaller gaps are better.
          The penalty counts minutes of hours gap, plus 240 per night shift gap
          and 120 per weekend shift gap. Timing excludes database reads and
          includes the greedy starting plan for OR-Tools.
        </p>
      </details>
    </>
  );
}
