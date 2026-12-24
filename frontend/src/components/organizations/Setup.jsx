import { NativeSelect } from "../../shared/ui/select.jsx";
import { Input } from "../../shared/ui/input.jsx";
import { Badge } from "../../shared/ui/badge.jsx";
import { Button } from "../../shared/ui/button.jsx";
import { Card } from "../../shared/ui/card.jsx";
import React from "react";
import { CalendarPlus, KeyRound, Plus } from "lucide-react";
import { d, date } from "../../shared/workspace.jsx";
import { active, titles, rights } from "./roles.js";
import { Access, Form } from "./Form.jsx";
import { Members } from "../employees/Members.jsx";

export function Setup() {
  return (
    <>
      <Members />
      <div className="splitgrid grid gap-[18px] mb-[20px] grid-cols-[1.15fr_1fr] max-[780.01px]:grid-cols-[minmax(0,_1fr)] max-[780.01px]:gap-[15px]">
        <div>
          <Card id="invite">
            <Form action="invite">
              <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
                Invite a member
              </h2>
              <p className="text-muted-foreground text-[13px]">
                Choose access and a job title. Share the one-time code
                privately. It expires in seven days.
              </p>
              <Access />
              <Button variant="default">
                <KeyRound />
                Create invitation
              </Button>
            </Form>
            {d.invites.map((i) => (
              <Form
                key={i.id}
                id={i.id}
                action="revoke"
                className="request flex items-center gap-[18px] flex-wrap [border-top:1px_solid_var(--line)] mt-[16px] pt-[16px] [&>.person]:min-w-[190px] max-[780.01px]:gap-[10px]"
              >
                <div className="grow [flex:1] min-w-[145px] wrap-anywhere">
                  <strong className="font-[610]">
                    {titles[i.access]} {i.job && "· " + i.job}
                  </strong>
                  <p className="text-muted-foreground text-[13px]">
                    Expires {date(i.expires)}
                  </p>
                  <code>{i.code}</code>
                </div>
                <Button>Revoke</Button>
              </Form>
            ))}
            <p className="text-muted-foreground text-[13px] hint mt-[18px] [&_a]:text-accent [&_a]:font-[600]">
              New users need the code and join page.{" "}
              <a
                className="text-inherit no-underline"
                href="/join/"
                onClick={(e) => {
                  e.preventDefault();
                  if (!navigator.clipboard) {
                    prompt("Copy this address", location.origin + "/join/");
                    return;
                  }
                  navigator.clipboard
                    .writeText(location.origin + "/join/")
                    .then(() => alert("Join link copied."))
                    .catch(() =>
                      prompt("Copy this address", location.origin + "/join/"),
                    );
                }}
              >
                Copy join link
              </a>
              . Existing users can join below.
            </p>
          </Card>
          <Card>
            <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
              Access roles
            </h2>
            {Object.entries(rights).map(([r, t]) => (
              <div
                className="request flex items-center gap-[18px] flex-wrap [border-top:1px_solid_var(--line)] mt-[16px] pt-[16px] [&>.person]:min-w-[190px] max-[780.01px]:gap-[10px]"
                key={r}
              >
                <strong className="font-[610]">{titles[r]}</strong>
                <p className="text-muted-foreground text-[13px] grow [flex:1] min-w-[145px] wrap-anywhere">
                  {t}
                </p>
              </div>
            ))}
            <p className="text-muted-foreground text-[13px] hint mt-[18px] [&_a]:text-accent [&_a]:font-[600]">
              A job title also enables personal shifts and leave requests.
            </p>
          </Card>
        </div>
        <div>
          <Card>
            <Form action="job">
              <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
                Job titles
              </h2>
              <div className="line flex items-center gap-[9px] flex-wrap">
                {d.jobs.map((j) => (
                  <Badge className="purple bg-secondary text-accent" key={j.id}>
                    {j.name}
                  </Badge>
                ))}
              </div>
              <label>
                New title
                <Input
                  required
                  maxLength={50}
                  name="name"
                  placeholder="e.g. Receptionist"
                />
              </label>
              <Button>
                <Plus />
                Add job title
              </Button>
            </Form>
          </Card>
          <Card>
            <Form action="shift">
              <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
                Add a shift
              </h2>
              <p className="text-muted-foreground text-[13px]">
                Times use India Standard Time (IST).
              </p>
              <NativeSelect required name="role" aria-label="Shift job">
                <option value="">Choose a job</option>
                {d.jobs.map((j) => (
                  <option key={j.id} value={j.id}>
                    {j.name}
                  </option>
                ))}
              </NativeSelect>
              <label>
                Start
                <Input name="start" type="datetime-local" required />
              </label>
              <label>
                End
                <Input name="end" type="datetime-local" required />
              </label>
              <label>
                People needed
                <Input
                  name="required_staff"
                  type="number"
                  min={1}
                  max={500}
                  defaultValue={1}
                  required
                />
              </label>
              <Button disabled={!d.jobs.length}>
                <CalendarPlus />
                Add shift
              </Button>
            </Form>
          </Card>
          {d.access === "owner" && (
            <Card>
              <Form action="rename">
                <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
                  Organization name
                </h2>
                <Input
                  required
                  name="name"
                  aria-label="Organization name"
                  defaultValue={active.name}
                  maxLength={100}
                />
                <Button>Rename organization</Button>
              </Form>
            </Card>
          )}
        </div>
      </div>
    </>
  );
}
