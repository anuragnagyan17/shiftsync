import { Button } from "../../shared/ui/button.jsx";
import React from "react";
import { useState } from "react";
import {
  ArrowRight,
  CalendarCheck2,
  ChartNoAxesCombined,
  Users,
} from "lucide-react";
import { d } from "../../shared/workspace.jsx";
import { Brand } from "../../shared/ui/Identity.jsx";
import { Theme } from "../settings/Theme.jsx";
import { Sample } from "./Sample.jsx";
import { Login } from "./Login.jsx";

export function Public() {
  const [show, toggle] = useState(false);
  const login = d.page === "login";
  const url = d.name
    ? d.org
      ? "/dashboard/"
      : "/organizations/"
    : "/accounts/login/";
  return (
    <div className="public max-w-[1240px] m-auto [padding:27px_5%_65px] max-[780.01px]:[&_header_.quiet_span]:hidden max-[520.01px]:[&_.logo]:text-[18px] max-[520.01px]:[&_.logo_svg]:w-[28px] [&>h1]:[margin:60px_0_24px] [&>.button]:w-fit">
      <header className="flex items-center justify-between flex-wrap gap-[14px] mb-[27px] [&_p]:mt-[5px] [&_p]:text-[14px]">
        <Brand />
        <div className="line flex items-center gap-[9px] flex-wrap">
          <Theme />
          {!login && (
            <Button asChild>
              <a className="button" href={url}>
                {d.name ? "Dashboard" : "Log in"}
                <ArrowRight />
              </a>
            </Button>
          )}
        </div>
      </header>
      {d.messages.map((m, i) => (
        <p
          key={i}
          className="text-[13px] notice p-[15px] bg-secondary text-accent rounded-[11px] my-[12px] mx-0"
        >
          {m}
        </p>
      ))}
      <div className="intro grid grid-cols-[1fr_1.15fr] items-center gap-[6%] [margin:7vh_0] [&_h1]:text-[clamp(42px,_5vw,_72px)] [&_h1]:leading-[1.06] [&_h1]:my-[20px] [&_h1]:mx-0 [&_h1_span]:text-accent [&_small]:text-accent [&_p]:text-[17px] [&_p]:leading-[1.7] [&_.button]:w-fit [&_.button]:mt-[24px] [&_.button]:min-h-[48px] [&_.fields]:max-w-[380px] [&_.fields]:w-full [&_.fields]:m-auto [&_.fields_p]:text-[15px] max-[780.01px]:grid-cols-[minmax(0,_1fr)] max-[780.01px]:gap-[40px] max-[780.01px]:[&_.art]:py-[15%] max-[780.01px]:[&_.art]:px-[6%] [&_.mini_.face]:w-[26px] [&_.mini_.face]:h-[26px]">
        {login ? (
          <Login show={show} toggle={toggle} />
        ) : (
          <div>
            <small className="text-[11px] uppercase tracking-[0.08em] font-[620] text-muted-foreground">
              Staff scheduling
            </small>
            <h1 className="text-[31px] font-[710] leading-[1.23] tracking-[-0.045em] max-[520.01px]:text-[27px]">
              Plan the week.
              <br />
              <span>Keep it fair.</span>
            </h1>
            <p className="text-muted-foreground text-[13px]">
              Build a roster around your team’s hours, rest time and approved
              leave. See who’s working and where you need cover.
            </p>
            <Button asChild variant="default">
              <a className="button" href={url}>
                {d.name ? "Open dashboard" : "Log in to ShiftSync"}
                <ArrowRight />
              </a>
            </Button>
          </div>
        )}
        <div className="art [background:radial-gradient(ellipse_at_top_right,_#c1adff,_transparent_64%),_linear-gradient(145deg,_#322383,_#7365f1)] py-[17%] px-[8%] rounded-[30px]">
          <Sample />
        </div>
      </div>
      {!login && (
        <>
          <div className="features grid [&_svg]:text-accent grid-cols-[repeat(3,_1fr)] gap-[38px] py-[36px] px-0 [border-block:1px_solid_var(--line)] mb-[35px] [&_svg]:w-[24px] [&_svg]:h-[24px] [&_h2]:[margin:12px_0_6px] max-[780.01px]:grid-cols-[minmax(0,_1fr)] max-[780.01px]:gap-[15px]">
            {[
              [
                CalendarCheck2,
                "Generate a roster",
                "Match available staff to shifts by role and weekly hours.",
              ],
              [
                Users,
                "Manage leave",
                "Review requests and see which shifts need a replacement.",
              ],
              [
                ChartNoAxesCombined,
                "Check coverage",
                "Spot staffing gaps and compare workloads across the team.",
              ],
            ].map(([Icon, title, text]) => (
              <section key={title}>
                <Icon />
                <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
                  {title}
                </h2>
                <p className="text-muted-foreground text-[13px]">{text}</p>
              </section>
            ))}
          </div>
          <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
            Common questions
          </h2>
          <details className="py-[16px] px-0 [border-bottom:1px_solid_var(--line)]">
            <summary className="cursor-pointer font-[610]">
              How are shifts assigned?
            </summary>
            Eligible staff with fewer hours get priority. For night shifts,
            fewer nights break ties.
          </details>
          <details className="py-[16px] px-0 [border-bottom:1px_solid_var(--line)]">
            <summary className="cursor-pointer font-[610]">
              Can employees request leave?
            </summary>
            Yes. Open My shifts, select the dates and submit the form for
            manager review.
          </details>
        </>
      )}
    </div>
  );
}
