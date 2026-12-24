import { NativeSelect } from "../shared/ui/select.jsx";
import { Input } from "../shared/ui/input.jsx";
import { Button } from "../shared/ui/button.jsx";
import React from "react";
import { useState } from "react";
import {
  Building2,
  CalendarCheck2,
  CalendarClock,
  CalendarDays,
  ChartNoAxesCombined,
  Clock3,
  LayoutDashboard,
  LogOut,
  Menu,
  X,
} from "lucide-react";
import { csrf, d, link } from "../shared/workspace.jsx";
import { Avatar, Brand } from "../shared/ui/Identity.jsx";
import { Theme } from "../components/settings/Theme.jsx";
import { Inbox } from "../components/notifications/Inbox.jsx";

export function Frame({ children }) {
  const [bell, setBell] = useState(null);
  const [open, set] = useState(false);
  const nav = [
    ...(d.manager
      ? [
          [LayoutDashboard, "Dashboard", "dashboard", "/dashboard/"],
          [CalendarDays, "Weekly roster", "web-roster", "/roster/"],
          [CalendarClock, "Leave requests", "web-leave", "/leave/"],
          [ChartNoAxesCombined, "Insights", "web-insights", "/insights/"],
        ]
      : []),
    ...(d.access === "hr"
      ? [[CalendarClock, "Leave requests", "web-leave", "/leave/"]]
      : []),
    ...(d.employee
      ? [[CalendarCheck2, "My shifts", "web-my-shifts", "/my-shifts/"]]
      : []),
    ...(d.employee || d.capabilities.includes("attendance")
      ? [[Clock3, "Attendance", "attendance", "/attendance/"]]
      : []),
    ...(d.capabilities.includes("attendance")
      ? [[ChartNoAxesCombined, "Reports & pay", "reports", "/reports/"]]
      : []),
    [Building2, "Organizations", "organizations", "/organizations/"],
  ];
  return (
    <div className="shell grid grid-cols-[222px_minmax(0,_1fr)] max-[1200.01px]:grid-cols-[192px_minmax(0,_1fr)] max-[1020.01px]:block print:block print:m-0 print:p-0 print:w-full">
      <div className="mobile print:hidden! hidden max-[1020.01px]:flex max-[1020.01px]:justify-between max-[1020.01px]:items-center max-[1020.01px]:py-[14px] max-[1020.01px]:px-[20px] max-[1020.01px]:bg-card max-[1020.01px]:[border-bottom:1px_solid_var(--line)]">
        <Brand />
        <Button
          aria-label="Toggle navigation"
          aria-expanded={open}
          onClick={() => set(!open)}
        >
          {open ? <X /> : <Menu />}
        </Button>
      </div>
      {d.org && <Inbox desktop={bell} />}
      <aside
        className={[
          "print:hidden! sticky top-0 h-screen flex flex-col [border-right:1px_solid_var(--line)] bg-card [padding:29px_16px_18px] overflow-auto [&_.logo]:ml-[10px] [&_small]:[margin:46px_13px_13px] max-[1020.01px]:hidden max-[1020.01px]:[&.shown]:block max-[1020.01px]:[&.shown]:static max-[1020.01px]:[&.shown]:h-auto max-[1020.01px]:[&.shown]:p-[16px] max-[1020.01px]:[&_:is(.logo,small)]:hidden",
          open ? "shown" : "",
        ].join(" ")}
      >
        <Brand />
        {d.org && (
          <form
            method="post"
            action="/organizations/"
            className="switcher [margin:24px_0_0] [&_select]:w-full [&_select]:bg-background [&_select]:font-[600] [&+small]:mt-[24px] min-w-0"
          >
            {csrf}
            <Input type="hidden" name="action" value="switch" />
            <NativeSelect
              aria-label="Active organization"
              name="target"
              value={d.org}
              onChange={(e) => e.target.form.requestSubmit()}
            >
              {d.workspaces.map((o) => (
                <option key={o.id} value={o.id}>
                  {o.name}
                </option>
              ))}
            </NativeSelect>
          </form>
        )}
        <small className="text-[11px] uppercase tracking-[0.08em] font-[620] text-muted-foreground">
          Workspace
        </small>
        <nav className="[&_a]:flex [&_a]:items-center [&_a:hover]:text-accent [&_a:hover]:bg-secondary [&_a:hover]:border-transparent [&_a]:font-[530] [&_a]:text-muted-foreground [&_a]:py-[12px] [&_a]:px-[13px] [&_a]:rounded-[10px] [&_a]:mb-[5px] [&_a]:gap-[9px] [&_.lucide]:w-[19px] [&_.lucide]:h-[19px] [&_b]:text-[11px] [&_b]:ml-auto [&_b]:bg-secondary [&_b]:text-accent [&_b]:py-[1px] [&_b]:px-[7px] [&_b]:rounded-[7px]">
          {nav.map(([Icon, title, key, path]) => (
            <a
              className="text-inherit no-underline aria-[current=page]:text-accent aria-[current=page]:bg-secondary aria-[current=page]:border-transparent"
              key={key}
              href={link(path)}
              aria-current={d.page === key ? "page" : undefined}
            >
              <Icon />
              {title}
              {key === "web-leave" && d.pending > 0 && <b>{d.pending}</b>}
            </a>
          ))}
        </nav>
        <div className="bottom mt-auto pt-[32px] [&>.quiet]:ml-[13px] max-[1020.01px]:pt-0">
          <div ref={setBell} />
          <Theme />
          <div className="account flex items-center gap-[9px] [border-top:1px_solid_var(--line)] [padding:18px_5px_0] mt-[12px] text-[13px] wrap-anywhere [&_form]:ml-auto">
            <Avatar name={d.name} />
            <div>
              <strong className="font-[610]">{d.name}</strong>
              <p className="text-muted-foreground text-[13px]">
                {d.workspaces.find((o) => o.id === d.org)?.access || "Account"}
              </p>
            </div>
            <form action="/accounts/logout/" method="post">
              {csrf}
              <Button variant="ghost" title="Log out" aria-label="Log out">
                <LogOut />
              </Button>
            </form>
          </div>
        </div>
      </aside>
      <main className="w-full min-w-0 max-w-[1480px] m-auto [padding:36px_clamp(20px,_3vw,_54px)_60px] [align-self:start] mt-0 max-[1020.01px]:pt-[24px] max-[520.01px]:[padding:22px_13px_40px] print:block print:m-0 print:p-0 print:w-full">
        {d.messages.map((m, i) => (
          <p
            className="text-[13px] notice p-[15px] bg-secondary text-accent rounded-[11px] my-[12px] mx-0"
            role="status"
            key={i}
          >
            {m}
          </p>
        ))}
        {children}
      </main>
    </div>
  );
}
