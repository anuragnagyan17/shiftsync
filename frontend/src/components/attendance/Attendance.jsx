import { toneClasses } from "@/shared/utils/tone";
import { Badge } from "../../shared/ui/badge.jsx";
import { Table } from "../../shared/ui/table.jsx";
import { Card } from "../../shared/ui/card.jsx";
import { NativeSelect } from "../../shared/ui/select.jsx";
import { Button } from "../../shared/ui/button.jsx";
import React from "react";
import { useEffect, useRef, useState } from "react";
import {
  Activity,
  CalendarDays,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Clock3,
  Download,
  Timer,
  Users,
} from "lucide-react";
import { byDay, duration, plus, stamp } from "../../shared/utils/time.js";
import { d, date, weekday } from "../../shared/workspace.jsx";
import { Avatar } from "../../shared/ui/Identity.jsx";
import { Empty, Header, Stats } from "../../shared/ui/Overview.jsx";
import { TimeClock } from "./TimeClock.jsx";
import { request } from "../../shared/services/apiClient.js";
import { useUpdates } from "../notifications/useUpdates.js";

export function Attendance() {
  const canReview = d.capabilities.includes("attendance");
  const [scope, setScope] = useState(canReview ? "team" : "mine"),
    [person, pick] = useState(""),
    [week, choose] = useState(""),
    [data, setData] = useState(null),
    [error, setError] = useState(""),
    [mode, setMode] = useState("entries");
  const token = useRef(0);
  const path =
    "attendance/timesheet/?scope=" + scope + (week ? "&week=" + week : "");
  async function load() {
    const key = ++token.current;
    try {
      const res = await request(path);
      if (key === token.current) {
        setData(res);
        setError("");
      }
    } catch (e) {
      if (key === token.current) {
        setError(e.message);
        setData(null);
      }
    }
  }
  useEffect(() => {
    setData(null);
    load();
    const timer = setInterval(() => {
      if (!document.hidden) load();
    }, 60000);
    return () => {
      clearInterval(timer);
      token.current++;
    };
  }, [path]);
  useUpdates(load);
  if (!data)
    return (
      <div role="status">
        {error || "Loading timesheet…"}
        {error && <Button onClick={load}>Retry</Button>}
      </div>
    );
  const rows = data.rows.filter(
    (r) => !person || String(r.employee) === person,
  );
  const current = rows.filter((r) => !r.ended);
  const worked = rows.reduce((sum, r) => sum + r.seconds, 0);
  const days = byDay(data.week, rows, data.now);
  const max = Math.max(3600, ...days.map((x) => x.seconds));
  const download =
    "/api/" +
    path +
    "&download=csv&org=" +
    d.org +
    (person ? "&person=" + person : "");
  const groups = new Map();
  for (const r of rows) {
    const g = groups.get(r.employee) || {
      name: r.name,
      count: 0,
      seconds: 0,
      active: false,
    };
    g.count++;
    g.seconds += r.seconds;
    g.active ||= !r.ended;
    groups.set(r.employee, g);
  }
  return (
    <div className="attendance [&_.chart_button:disabled]:cursor-default [&_.chart_button:disabled]:opacity-[1] [&_.panel+.panel]:mt-[20px]! [&_.metric]:min-w-0 [&_.metric_strong]:text-[clamp(17px,_1.65vw,_25px)] [&_.scroll]:text-left max-[560.01px]:[&_.metric_.tile]:hidden max-[560.01px]:[&_.chart_button]:text-[10px] max-[560.01px]:[&_.chart_button]:wrap-anywhere max-[560.01px]:[&_.chart_button]:min-w-0">
      <Header
        title="Attendance"
        subtitle={
          data.team
            ? "Team timesheets and clock activity"
            : "Your weekly timesheet"
        }
      >
        <Button asChild variant="default">
          <a className="button" href={download}>
            <Download />
            Export CSV
          </a>
        </Button>
      </Header>
      {d.employee && <TimeClock />}
      <div className="between sheet-tools flex items-center justify-between flex-wrap gap-[14px] [margin:0_0_20px] [&_.week]:p-0 [&_.week]:gap-[6px] [&_.week_button]:[border:none] [&_.week_button]:py-0 [&_.week_button]:px-[7px] [&_.week_button]:min-h-[36px] max-[560.01px]:[&_select]:max-w-[235px]">
        <div className="line flex items-center gap-[9px] flex-wrap">
          <div className="week flex items-center font-[530] text-[13px] text-inherit bg-card [border:1px_solid_var(--line)] rounded-[10px] min-h-[39px] p-0 gap-[6px] [&_a]:grid [&_a]:place-items-center [&_a]:w-[32px] [&_a]:min-h-[36px] [&_a]:text-muted-foreground [&_a:hover]:text-accent">
            <Button
              aria-label="Previous week"
              onClick={() => choose(plus(data.week, -7))}
            >
              <ChevronLeft />
            </Button>
            <CalendarDays />
            {date(data.week)} – {date(plus(data.week, 6))}{" "}
            {plus(data.week, 6).slice(0, 4)}
            <Button
              aria-label="Next week"
              onClick={() => choose(plus(data.week, 7))}
            >
              <ChevronRight />
            </Button>
          </div>
          {week && <Button onClick={() => choose("")}>This week</Button>}
        </div>
        <div className="line flex items-center gap-[9px] flex-wrap">
          {canReview && d.employee && (
            <NativeSelect
              aria-label="Timesheet scope"
              value={scope}
              onChange={(e) => {
                setScope(e.target.value);
                pick("");
              }}
            >
              <option value="team">Team</option>
              <option value="mine">My time</option>
            </NativeSelect>
          )}
          {data.team && (
            <NativeSelect
              aria-label="Filter employee"
              value={person}
              onChange={(e) => pick(e.target.value)}
            >
              <option value="">All employees</option>
              {data.people.map((p) => (
                <option value={p.id} key={p.id}>
                  {p.name}
                </option>
              ))}
            </NativeSelect>
          )}
        </div>
      </div>
      <Stats
        items={[
          [Timer, "Time logged", duration(worked), "purple"],
          [
            CheckCircle2,
            "Closed sessions",
            rows.length - current.length,
            "mint",
          ],
          [Activity, "Open sessions", current.length, "blue"],
          data.team
            ? [Users, "People logged", groups.size, "peach"]
            : [
                Clock3,
                "Scheduled",
                Number(data.scheduled.toFixed(2)) + " h",
                "peach",
              ],
        ]}
      />
      <Card>
        <div className="between flex items-center justify-between flex-wrap gap-[14px]">
          <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
            Daily hours
          </h2>
          <p className="text-muted-foreground text-[13px]">
            IST · Includes active sessions through {stamp(data.now)}
          </p>
        </div>
        <div className="chart grid grid-cols-[repeat(7,_1fr)] gap-[5px] mt-[21px] [background:repeating-linear-gradient(_to_top,_transparent_0_32px,_var(--line)_32px_33px_)] [&_button]:py-[8px] [&_button]:px-0 [&_button]:bg-transparent [&_button]:[border:1px_solid_transparent] [&_button]:flex-col [&_button]:text-muted-foreground [&_button]:text-[12px] [&_button]:gap-[6px] [&_button[aria-pressed=true]]:bg-secondary [&_button[aria-pressed=true]]:text-accent [&_button_span]:font-[650] [&_button_span]:text-foreground max-[780.01px]:[&_button]:text-[11px] max-[780.01px]:gap-[1px] max-[520.01px]:[&_button]:text-[10px] [&_button_.day-number]:[font-weight:inherit] [&_button_.day-number]:text-inherit">
          {days.map((x) => (
            <Button key={x.day} title={duration(x.seconds)} disabled>
              <span>
                {x.seconds ? Number((x.seconds / 3600).toFixed(2)) + "h" : "–"}
              </span>
              <div className="column flex flex-col justify-end w-[50%] max-w-[42px] h-[113px] [border-radius:7px_7px_2px_2px] overflow-hidden [&_b]:[background:linear-gradient(#8676f7,_var(--primary))] [&_b]:[border-radius:5px_5px_0_0] [&_i]:bg-[#f5b75b] [&_i]:[border-radius:5px_5px_0_0]">
                <b
                  style={{
                    height: x.seconds
                      ? Math.max(3, (x.seconds / max) * 100) + "%"
                      : 0,
                  }}
                />
              </div>
              {weekday(x.day)} {x.day.slice(-2)}
            </Button>
          ))}
        </div>
      </Card>
      <Card>
        <div className="between flex items-center justify-between flex-wrap gap-[14px]">
          <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
            Weekly timesheet
          </h2>
          {data.team && (
            <div className="line flex items-center gap-[9px] flex-wrap">
              {["entries", "summary"].map((x) => (
                <Button
                  key={x}
                  aria-pressed={mode === x}
                  onClick={() => setMode(x)}
                >
                  {x === "entries" ? "Sessions" : "By employee"}
                </Button>
              ))}
            </div>
          )}
        </div>
        {!rows.length ? (
          <Empty>No time recorded for this week.</Empty>
        ) : (
          <div className="scroll overflow-auto mt-[16px]">
            <Table>
              <thead>
                <tr className="print:break-inside-avoid">
                  <th className="text-[11px] uppercase tracking-[0.08em] font-[620] text-muted-foreground py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]">
                    Employee
                  </th>
                  {mode === "summary" && data.team ? (
                    <th className="text-[11px] uppercase tracking-[0.08em] font-[620] text-muted-foreground py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]">
                      Sessions
                    </th>
                  ) : (
                    <>
                      <th className="text-[11px] uppercase tracking-[0.08em] font-[620] text-muted-foreground py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]">
                        Clock in
                      </th>
                      <th className="text-[11px] uppercase tracking-[0.08em] font-[620] text-muted-foreground py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]">
                        Clock out
                      </th>
                      <th className="text-[11px] uppercase tracking-[0.08em] font-[620] text-muted-foreground py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]">
                        Shift
                      </th>
                    </>
                  )}
                  <th className="text-[11px] uppercase tracking-[0.08em] font-[620] text-muted-foreground py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]">
                    Time in week
                  </th>
                  <th className="text-[11px] uppercase tracking-[0.08em] font-[620] text-muted-foreground py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]">
                    Status
                  </th>
                </tr>
              </thead>
              <tbody>
                {mode === "summary" && data.team
                  ? [...groups].map(([id, g]) => (
                      <tr className="print:break-inside-avoid" key={id}>
                        <td className="py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]">
                          <div className="person flex items-center gap-[9px]">
                            <Avatar name={g.name} />
                            {g.name}
                          </div>
                        </td>
                        <td className="py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]">
                          {g.count}
                        </td>
                        <td className="py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]">
                          {duration(g.seconds)}
                        </td>
                        <td className="py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]">
                          {g.active ? "Active" : "Closed"}
                        </td>
                      </tr>
                    ))
                  : rows.map((r) => (
                      <tr className="print:break-inside-avoid" key={r.id}>
                        <td className="py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]">
                          <div className="person flex items-center gap-[9px]">
                            <Avatar name={r.name} />
                            {r.name}
                          </div>
                        </td>
                        <td className="py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]">
                          {stamp(r.started)}
                        </td>
                        <td className="py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]">
                          {r.ended ? stamp(r.ended) : "–"}
                        </td>
                        <td className="py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]">
                          {r.scheduled ? "Scheduled" : "Unscheduled"}
                        </td>
                        <td className="py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]">
                          <strong className="font-[610]">
                            {duration(r.seconds)}
                            {r.clipped ? " *" : ""}
                          </strong>
                        </td>
                        <td className="py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]">
                          <Badge
                            className={toneClasses(r.ended ? "purple" : "mint")}
                          >
                            {r.ended ? "Closed" : "Active"}
                          </Badge>
                        </td>
                      </tr>
                    ))}
              </tbody>
            </Table>
          </div>
        )}
        {rows.some((r) => r.clipped) && (
          <p className="text-muted-foreground text-[13px]">
            * Only time inside the selected week is counted.
          </p>
        )}
      </Card>
    </div>
  );
}
