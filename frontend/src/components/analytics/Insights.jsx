import { toneClasses } from "@/shared/utils/tone";
import { Button } from "../../shared/ui/button.jsx";
import { Card } from "../../shared/ui/card.jsx";
import React from "react";
import { useState } from "react";
import {
  ChartPie,
  CircleCheck,
  Clock3,
  Moon,
  ShieldCheck,
  TriangleAlert,
} from "lucide-react";
import { d, weekday } from "../../shared/workspace.jsx";
import { Empty, Header, Stats, Week } from "../../shared/ui/Overview.jsx";
import { pct } from "../../shared/percentage.js";

export function Insights() {
  const [night, set] = useState(false);
  const people = [...d.people].sort((a, b) =>
    night ? b.nights - a.nights : b.hours - a.hours,
  );
  const max = Math.max(0, ...people.map((p) => p.nights));
  return (
    <>
      <Header
        title="Insights"
        subtitle="Coverage, workload and scheduling rules"
      >
        <Week />
      </Header>
      <Stats
        items={[
          [ChartPie, "Weekly coverage", pct(d.filled, d.total), "purple"],
          [
            ShieldCheck,
            "Rule violations",
            d.issues.length,
            d.issues.length ? "peach" : "mint",
          ],
          [Clock3, "Hours range", d.spread.join("–") + " h", "blue"],
          [Moon, "Most nights", max, "peach"],
        ]}
      />
      <div className="splitgrid grid gap-[18px] mb-[20px] grid-cols-[1.15fr_1fr] max-[780.01px]:grid-cols-[minmax(0,_1fr)] max-[780.01px]:gap-[15px]">
        <Card>
          <div className="between flex items-center justify-between flex-wrap gap-[14px]">
            <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
              Workload
            </h2>
            <div className="line flex items-center gap-[9px] flex-wrap">
              <Button aria-pressed={!night} onClick={() => set(false)}>
                Hours
              </Button>
              <Button aria-pressed={night} onClick={() => set(true)}>
                Nights
              </Button>
            </div>
          </div>
          {people.map((p, i) => {
            const v = night ? p.nights : p.hours,
              cap = night ? max : p.cap;
            return (
              <div
                className="workload grid grid-cols-[34%_1fr_60px] items-center gap-[12px] mt-[19px] text-[13px] [&_div]:bg-background [&_div]:rounded-[8px] [&_i]:block [&_i]:h-[9px] [&_i]:bg-primary [&_i]:rounded-[8px] max-[520.01px]:gap-[6px] max-[520.01px]:text-[12px] p-[14px] bg-[#7869ef0d] rounded-[10px] mb-[12px] [&_b]:block [&_b]:mt-[5px] [&_b]:text-[16px]"
                key={i}
              >
                <span>{p.name}</span>
                <div>
                  <i
                    style={{
                      width: Math.min(100, (100 * v) / (cap || 1)) + "%",
                    }}
                  />
                </div>
                <strong className="font-[610]">
                  {night ? v : v + " / " + cap}
                </strong>
              </div>
            );
          })}
          {!people.length && <Empty>No active employees.</Empty>}
        </Card>
        <div>
          <Card>
            <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
              Coverage by shift
            </h2>
            <div className="heat grid grid-cols-[auto_repeat(7,_1fr)] gap-[5px] text-center capitalize text-[12px] my-[18px] mx-0 [&_i]:rounded-[6px] [&_i]:py-[10px] [&_i]:px-0 [&_i]:font-bold [&_i]:not-italic [&_.none]:bg-background max-[520.01px]:text-[10px] max-[520.01px]:gap-[3px]">
              <span />
              {d.days.map((v) => (
                <span key={v}>{weekday(v)}</span>
              ))}
              {d.heat.map(([k, states]) => (
                <React.Fragment key={k}>
                  <span>{k}</span>
                  {states.map((s, i) => (
                    <i
                      className={toneClasses(s)}
                      title={weekday(d.days[i]) + " " + k + " · " + s}
                      key={i}
                    >
                      {s === "ok" ? "✓" : s === "short" ? "!" : "–"}
                    </i>
                  ))}
                </React.Fragment>
              ))}
            </div>
            <p className="text-muted-foreground text-[13px]">
              ✓ Covered　 ! Short　 – No shift
            </p>
          </Card>
          <Card>
            <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
              Rule check
            </h2>
            {d.issues.length ? (
              d.issues.map((x, i) => (
                <p
                  className="text-[13px] notice peach p-[15px] rounded-[11px] my-[12px] mx-0 bg-warning-soft text-warning"
                  key={i}
                >
                  <TriangleAlert /> {x}
                </p>
              ))
            ) : (
              <div className="task flex items-center [border:0] bg-transparent gap-[13px] justify-start text-left w-full py-[19px] px-0 text-foreground text-[14px] [border-bottom:1px_solid_var(--line)]! rounded-[0] [&>.lucide:last-child]:ml-auto [&>.lucide:last-child]:text-muted-foreground">
                <CircleCheck />
                <div>
                  <strong className="font-[610]">All clear</strong>
                  <p className="text-muted-foreground text-[13px]">
                    No scheduling violations found this week.
                  </p>
                </div>
              </div>
            )}
          </Card>
        </div>
      </div>
    </>
  );
}
