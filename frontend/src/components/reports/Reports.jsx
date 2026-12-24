import { NativeSelect } from "../../shared/ui/select.jsx";
import { Input } from "../../shared/ui/input.jsx";
import { Button } from "../../shared/ui/button.jsx";
import React from "react";
import { useEffect, useState } from "react";
import {
  CalendarDays,
  Clock3,
  Download,
  Printer,
  Timer,
  Wallet,
} from "lucide-react";
import { plus } from "../../shared/utils/time.js";
import { calculate, hours, sum } from "../payroll/pay.js";
import { Header, Stats } from "../../shared/ui/Overview.jsx";
import { request } from "../../shared/services/apiClient.js";
import { save } from "./download.js";
import { money } from "../payroll/currency.js";
import { Workload } from "../analytics/Workload.jsx";
import { Payroll } from "../payroll/Payroll.jsx";

const days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
export function Reports() {
  const [data, setData] = useState(null),
    [week, setWeek] = useState(""),
    [error, setError] = useState(""),
    [refresh, reload] = useState(0);
  const [role, setRole] = useState(""),
    [selected, select] = useState(null);
  const [rate, setRate] = useState("250"),
    [limit, setLimit] = useState("40"),
    [factor, setFactor] = useState("1.5"),
    [rates, setRates] = useState({});
  useEffect(() => {
    let active = true;
    setData(null);
    setError("");
    request("reports/" + (week ? "?week=" + week : ""))
      .then((v) => {
        if (active) setData(v);
      })
      .catch((e) => {
        if (active) setError(e.message);
      });
    return () => {
      active = false;
    };
  }, [week, refresh]);
  if (!data)
    return (
      <div role="status">
        {error || "Loading report…"}{" "}
        {error && (
          <Button
            onClick={() => {
              setWeek("");
              reload(refresh + 1);
            }}
          >
            Retry current week
          </Button>
        )}
      </div>
    );
  const start = data.week;
  const rows = data.rows.filter((r) => !role || r.role === role);
  const payroll = rows.map((r) =>
    calculate(r, rates[r.id] || rate, limit, factor),
  );
  const valid =
    payroll.every(Boolean) && !!calculate({ worked: [] }, rate, limit, factor);
  const total = (fn) => sum(rows.map(fn));
  const daily = days.map((day, i) => ({
    day,
    date: plus(start, i),
    worked: total((r) => r.worked[i]),
    planned: total((r) => r.plan[i]),
  }));
  const max = Math.max(1, ...daily.flatMap((d) => [d.worked, d.planned]));
  const worked = total((r) => sum(r.worked)),
    prior = total((r) => r.prior);
  const pending = total((r) => r.pending);
  const change = data.future
    ? "Upcoming week"
    : prior
      ? ((worked / prior - 1) * 100).toFixed(1) + "% vs previous week"
      : "No comparable hours last week";
  function move(day) {
    setWeek(day);
    select(null);
    setRole("");
  }
  function downloadPay() {
    save("gross-estimate-" + start, [
      [
        "Organization",
        "Monday IST",
        "ID",
        "Employee",
        "Role",
        "INR per hour",
        "OT after hours",
        "OT multiplier",
        "Regular seconds",
        "OT seconds",
        "Regular INR",
        "OT INR",
        "Gross estimate INR",
        "Open excluded",
        "Unscheduled closed sessions",
      ],
      ...payroll.map((r) => [
        data.organization,
        start,
        r.id,
        r.name,
        r.role,
        r.rate,
        limit,
        factor,
        r.regular,
        r.overtime,
        ...[r.base, r.extra, r.gross].map((n) => (n / 100).toFixed(2)),
        r.pending,
        r.unmatched,
      ]),
    ]);
  }
  function downloadWork() {
    save("workforce-" + start, [
      [
        "Organization",
        "Date IST",
        "ID",
        "Employee",
        "Role",
        "Assigned seconds",
        "Closed seconds",
      ],
      ...rows.flatMap((r) =>
        daily.map((d, i) => [
          data.organization,
          d.date,
          r.id,
          r.name,
          r.role,
          r.plan[i],
          r.worked[i],
        ]),
      ),
    ]);
  }
  return (
    <div className="reports print:[&_header_button]:hidden! print:[&_.reportTools_button]:hidden! print:[&_.between_button]:hidden! print:[&_.reportTable_input]:hidden! print:[&>.reportTools]:hidden! [&_.metric_strong]:text-[clamp(16px,_1.5vw,_24px)] [&_.metric_strong]:wrap-anywhere [&_.metric>div]:min-w-0 [&_.between]:flex [&_.between]:flex-wrap [&_.between]:gap-[14px] [&_.between]:items-center [&_p]:text-[13px] [&_p]:leading-[1.65]  [&_small]:leading-[1.65]  print:[print-color-adjust:exact] print:[&_.metrics]:grid-cols-[repeat(4,_1fr)] print:[&_section+section]:[break-before:page]">
      <Header
        title="Workforce reports"
        subtitle={
          data.organization + " · " + start + " — " + plus(start, 6) + " · IST"
        }
      >
        <Button disabled={!rows.length} onClick={downloadWork}>
          <Download />
          Hours CSV
        </Button>
        <Button onClick={() => window.print()} disabled={!valid}>
          <Printer />
          Print / PDF
        </Button>
      </Header>
      <div className="reportTools flex flex-wrap gap-[9px] items-center [margin:16px_0_20px] [&_label]:grid [&_label]:gap-[6px] [&_label]:text-[12px] [&_label]:font-[600] [&_input]:max-w-[165px]">
        <Button onClick={() => move(plus(start, -7))}>← Previous</Button>
        <Input
          type="date"
          aria-label="Week containing"
          value={start}
          onChange={(e) => move(e.target.value)}
        />
        <Button onClick={() => move(plus(start, 7))}>Next →</Button>
        <NativeSelect
          aria-label="Job role"
          value={role}
          onChange={(e) => {
            setRole(e.target.value);
            select(null);
          }}
        >
          <option value="">All roles</option>
          {[...new Set(data.rows.map((r) => r.role))].map((v) => (
            <option key={v}>{v}</option>
          ))}
        </NativeSelect>
        <Button onClick={() => reload(refresh + 1)}>Refresh</Button>
      </div>
      <Stats
        items={[
          [
            CalendarDays,
            "Assigned hours",
            hours(total((r) => sum(r.plan))),
            "blue",
          ],
          [Clock3, "Closed hours", hours(worked), "green"],
          [
            Timer,
            "Overtime hours",
            valid ? hours(sum(payroll.map((r) => r.overtime))) : "—",
            "orange",
          ],
          [
            Wallet,
            "Estimated gross",
            valid ? money(sum(payroll.map((r) => r.gross))) : "—",
            "purple",
          ],
        ]}
      />
      <Workload
        role={role}
        rows={rows}
        change={change}
        daily={daily}
        selected={selected}
        select={select}
        max={max}
        worked={worked}
        valid={valid}
        payroll={payroll}
        data={data}
      />
      <Payroll
        data={data}
        start={start}
        role={role}
        valid={valid}
        rows={rows}
        downloadPay={downloadPay}
        rate={rate}
        setRate={setRate}
        limit={limit}
        setLimit={setLimit}
        factor={factor}
        setFactor={setFactor}
        pending={pending}
        total={total}
        payroll={payroll}
        rates={rates}
        setRates={setRates}
      />
    </div>
  );
}
