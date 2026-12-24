import { Textarea } from "../../shared/ui/textarea.jsx";
import { Input } from "../../shared/ui/input.jsx";
import { Badge } from "../../shared/ui/badge.jsx";
import { Card } from "../../shared/ui/card.jsx";
import { Button } from "../../shared/ui/button.jsx";
import React from "react";
import { CalendarClock, CalendarDays, Clock3, Users } from "lucide-react";
import { csrf, d, date, weekday } from "../../shared/workspace.jsx";
import { Empty, Header, Stats } from "../../shared/ui/Overview.jsx";
import { Requests } from "../leave/Requests.jsx";
import { TimeClock } from "../attendance/TimeClock.jsx";

export function MyShifts() {
  const next = d.shifts[0];
  return (
    <>
      <Header title="My shifts" subtitle={d.name + " · " + d.role}>
        <Button asChild variant="default">
          <a className="button" href="#apply">
            <CalendarClock />
            Request leave
          </a>
        </Button>
      </Header>
      <TimeClock />
      <Stats
        items={[
          [CalendarDays, "Next shift", next ? date(next.date) : "—", "purple"],
          [Clock3, "Next shift week", d.hours + " / " + d.cap + " h", "mint"],
          [Users, "Upcoming shifts", d.shifts.length, "blue"],
          [CalendarClock, "Scheduled hours", d.upcoming + " h", "peach"],
        ]}
      />
      <div className="overview grid gap-[18px] mb-[20px] [&>.panel+.panel]:mt-0 grid-cols-[minmax(0,_1.85fr)_minmax(300px,_1fr)] max-[780.01px]:grid-cols-[minmax(0,_1fr)] max-[780.01px]:gap-[15px]">
        <Card>
          <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
            Upcoming shifts
          </h2>
          {d.shifts.map((s, i) => (
            <div
              className="request flex items-center gap-[18px] flex-wrap [border-top:1px_solid_var(--line)] mt-[16px] pt-[16px] [&>.person]:min-w-[190px] max-[780.01px]:gap-[10px]"
              key={i}
            >
              <div className="datebox grid place-items-center bg-secondary text-accent flex-none rounded-[13px] w-[69px] h-[59px] text-[12px] p-[6px] max-[520.01px]:w-[58px]">
                {weekday(s.date)}
                <strong className="font-[610]">{date(s.date)}</strong>
              </div>
              <div className="grow [flex:1] min-w-[145px] wrap-anywhere">
                <strong className="font-[610]">
                  {s.time} · {s.role}
                </strong>
                <p className="text-muted-foreground text-[13px]">
                  {s.peers.length
                    ? "With " + s.peers.join(", ")
                    : "Working solo"}
                </p>
              </div>
              {i === 0 && (
                <Badge className="purple bg-secondary text-accent">
                  Next shift
                </Badge>
              )}
            </div>
          ))}
          {!next && <Empty>No upcoming shifts yet.</Empty>}
        </Card>
        <div>
          <Card
            as="form"
            className="fields grid gap-[17px] [&_label]:grid [&_label]:gap-[6px] [&_label]:font-[560] [&_label]:text-[13px] [&_label]:min-w-0 [&_:is(input,textarea)]:w-full [&_:is(input,textarea)]:min-w-0 [&_:is(input,textarea)]:text-[15px] [&_:is(input,textarea)]:min-h-[44px] [&_:is(input,textarea)]:p-[10px] [&_:is(input,textarea)]:font-[400] [&_h1]:text-[36px] [&_h1]:m-0"
            method="post"
            id="apply"
          >
            {csrf}
            <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
              Request leave
            </h2>
            {d.errors.map((e, i) => (
              <div
                role="alert"
                className="notice peach p-[15px] rounded-[11px] my-[12px] mx-0 bg-warning-soft text-warning"
                key={i}
              >
                {e}
              </div>
            ))}
            {["start_date", "end_date"].map((n, i) => (
              <label key={n}>
                {i ? "End date" : "Start date"}
                <Input
                  type="date"
                  required
                  name={n}
                  defaultValue={d.values[n] || ""}
                />
              </label>
            ))}
            <label>
              Reason (optional)
              <Textarea
                name="reason"
                rows="3"
                defaultValue={d.values.reason || ""}
              />
            </label>
            <Button variant="default">Submit request</Button>
          </Card>
          <Requests />
        </div>
      </div>
    </>
  );
}
