import { Table } from "../../shared/ui/table.jsx";
import { Input } from "../../shared/ui/input.jsx";
import { Button } from "../../shared/ui/button.jsx";
import { Card } from "../../shared/ui/card.jsx";
import React from "react";
import { Download } from "lucide-react";
import { hours } from "./pay.js";
import { money } from "./currency.js";

export function Payroll({
  data,
  start,
  role,
  valid,
  rows,
  downloadPay,
  rate,
  setRate,
  limit,
  setLimit,
  factor,
  setFactor,
  pending,
  total,
  payroll,
  rates,
  setRates,
}) {
  return (
    <Card>
      <div className="between flex items-center justify-between flex-wrap gap-[14px]">
        <div>
          <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
            Weekly payroll estimate
          </h2>
          <p className="text-muted-foreground text-[13px]">
            {data.organization} · {start} · {role || "All roles"}
          </p>
        </div>
        <Button
          variant="default"
          disabled={!valid || !rows.length}
          onClick={downloadPay}
        >
          <Download />
          Payroll CSV
        </Button>
      </div>
      <p className="text-muted-foreground text-[13px]">
        Sample rules for this tab only. Unscheduled work counts. Taxes,
        deductions and paid leave are excluded.
      </p>
      <div className="reportTools flex flex-wrap gap-[9px] items-center [margin:16px_0_20px] [&_label]:grid [&_label]:gap-[6px] [&_label]:text-[12px] [&_label]:font-[600] [&_input]:max-w-[165px]">
        {[
          ["Default ₹ / hour", rate, setRate],
          ["Overtime after (h)", limit, setLimit],
          ["Overtime multiplier", factor, setFactor],
        ].map(([label, v, set]) => (
          <label key={label}>
            {label}
            <Input
              inputMode="decimal"
              value={v}
              onChange={(e) => set(e.target.value)}
            />
          </label>
        ))}
      </div>
      {!valid && (
        <p className="text-muted-foreground text-[13px]" role="alert">
          Use rates from ₹0 to ₹10,00,000, hours from 0 to 168 and multipliers
          from 1 to 10. Use up to two decimals.
        </p>
      )}
      <p className="text-muted-foreground text-[13px]">
        {pending} open sessions excluded · {total((r) => r.unmatched)}{" "}
        unscheduled closed sessions · Blank rates use the default.
      </p>
      <div className="reportTable overflow-auto [&_input]:w-[96px] [&_input]:p-[6px] [&_td:last-child]:font-[700] print:overflow-visible">
        <Table>
          <thead>
            <tr className="print:break-inside-avoid">
              {[
                "Employee",
                "₹ / hour",
                "Regular h",
                "OT h",
                "Regular pay",
                "OT pay",
                "Gross",
              ].map((v) => (
                <th
                  className="text-[11px] uppercase tracking-[0.08em] font-[620] text-muted-foreground py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]"
                  key={v}
                >
                  {v}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => {
              const p = payroll[i];
              return (
                <tr className="print:break-inside-avoid" key={r.id}>
                  <td className="py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]">
                    {r.name}
                    <br />
                    <small className="text-[11px] uppercase tracking-[0.08em] font-[620] text-muted-foreground">
                      {r.role}
                      {r.pending ? " · Open" : ""}
                    </small>
                  </td>
                  <td className="py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]">
                    <Input
                      aria-label={"Hourly rate for " + r.name}
                      inputMode="decimal"
                      placeholder={rate}
                      value={rates[r.id] || ""}
                      onChange={(e) =>
                        setRates({ ...rates, [r.id]: e.target.value })
                      }
                    />
                    <span className="printRate hidden print:inline">
                      {p?.rate}
                    </span>
                  </td>
                  {p ? (
                    [
                      hours(p.regular),
                      hours(p.overtime),
                      money(p.base),
                      money(p.extra),
                      money(p.gross),
                    ].map((v, j) => (
                      <td
                        className="py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]"
                        key={j}
                      >
                        {v}
                      </td>
                    ))
                  ) : (
                    <td
                      className="py-[15px] px-[4px] [border-bottom:1px_solid_var(--line)]"
                      colSpan="5"
                    >
                      Check rate or rules
                    </td>
                  )}
                </tr>
              );
            })}
          </tbody>
        </Table>
      </div>
      {!rows.length && (
        <p className="text-muted-foreground text-[13px]">
          No employees in this selection.
        </p>
      )}
    </Card>
  );
}
