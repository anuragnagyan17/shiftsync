import { Input } from "../../shared/ui/input.jsx";
import { Button } from "../../shared/ui/button.jsx";
import { Card } from "../../shared/ui/card.jsx";
import { titles } from "../organizations/roles.js";
import React from "react";
import { useState } from "react";
import { UserPlus } from "lucide-react";
import { d } from "../../shared/workspace.jsx";
import { Avatar } from "../../shared/ui/Identity.jsx";
import { Access, Form } from "../organizations/Form.jsx";

export function Members() {
  const [q, search] = useState("");
  const members = d.members.filter((m) =>
    m.name.toLowerCase().includes(q.toLowerCase()),
  );
  return (
    <Card>
      <div className="between flex items-center justify-between flex-wrap gap-[14px]">
        <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
          Team members{" "}
          <em className="not-italic font-[500] ml-[5px] text-muted-foreground text-[13px]">
            {d.members.length}
          </em>
        </h2>
        <Button asChild variant="default">
          <a className="button" href="#invite">
            <UserPlus />
            Invite member
          </a>
        </Button>
      </div>
      <div className="team-tools flex items-center justify-between gap-[8px] flex-wrap [padding:14px_0_0] [&_input]:[width:min(100%,_300px)] [&_a]:text-[13px] [&_a]:font-[550] [&_a]:text-accent">
        <Input
          type="search"
          aria-label="Search team"
          placeholder="Search team members"
          value={q}
          onChange={(e) => search(e.target.value)}
        />
        <a className="text-inherit no-underline" href="#workspaces">
          Switch, join or create →
        </a>
      </div>
      {!members.length && (
        <p className="text-muted-foreground text-[13px]">
          No matching members.
        </p>
      )}
      {members.map((m) => (
        <div
          className="request flex items-center gap-[18px] flex-wrap [border-top:1px_solid_var(--line)] mt-[16px] pt-[16px] [&>.person]:min-w-[190px] max-[780.01px]:gap-[10px]"
          key={m.id}
        >
          <div className="person flex items-center gap-[9px]">
            <Avatar name={m.name} />
            <div>
              <strong className="font-[610]">{m.name}</strong>
              <p className="text-muted-foreground text-[13px]">
                {titles[m.access]} · {m.active ? "Active" : "Suspended"}
              </p>
            </div>
          </div>
          {m.editable ? (
            <>
              <Form
                className="line grow flex items-center gap-[9px] flex-wrap [flex:1] min-w-[145px] wrap-anywhere"
                action="edit"
                id={m.id}
              >
                <Access member={m} />
                <Button>Save</Button>
              </Form>
              <Form
                className="line flex items-center gap-[9px] flex-wrap"
                action="toggle"
                id={m.id}
                confirmText={
                  m.active
                    ? "Suspend " +
                      m.name +
                      " in this organization? Their existing assignments will stay on the roster."
                    : null
                }
              >
                <Button>{m.active ? "Suspend" : "Restore"}</Button>
              </Form>
            </>
          ) : (
            <p className="text-muted-foreground text-[13px]">
              {d.jobs.find((j) => j.id === m.job)?.name ||
                "No scheduled shifts"}
            </p>
          )}
        </div>
      ))}
    </Card>
  );
}
