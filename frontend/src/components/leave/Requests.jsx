import { Button } from "../../shared/ui/button.jsx";
import { NativeSelect } from "../../shared/ui/select.jsx";
import { Card } from "../../shared/ui/card.jsx";
import React from "react";
import { useState } from "react";
import { Check, X } from "lucide-react";
import { csrf, d, date } from "../../shared/workspace.jsx";
import { Avatar } from "../../shared/ui/Identity.jsx";
import { Empty, Status } from "../../shared/ui/Overview.jsx";

export function Requests({ manager = false }) {
  const [filter, set] = useState(manager ? "pending" : "all");
  const items = d.requests.filter(
    (r) => filter === "all" || r.status === filter,
  );
  return (
    <Card>
      <div className="between flex items-center justify-between flex-wrap gap-[14px]">
        <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
          {manager ? "Requests" : "My leave history"}
        </h2>
        <NativeSelect
          aria-label="Request status"
          value={filter}
          onChange={(e) => set(e.target.value)}
        >
          {["all", "pending", "approved", "rejected"].map((s) => (
            <option key={s} value={s}>
              {s === "all" ? "All statuses" : s[0].toUpperCase() + s.slice(1)}
            </option>
          ))}
        </NativeSelect>
      </div>
      {items.map((r) => (
        <div
          className="request flex items-center gap-[18px] flex-wrap [border-top:1px_solid_var(--line)] mt-[16px] pt-[16px] [&>.person]:min-w-[190px] max-[780.01px]:gap-[10px]"
          key={r.id}
        >
          {manager && (
            <div className="person flex items-center gap-[9px]">
              <Avatar name={r.name} />
              <div>
                <strong className="font-[610]">{r.name}</strong>
                <p className="text-muted-foreground text-[13px]">{r.role}</p>
              </div>
            </div>
          )}
          <div className="grow [flex:1] min-w-[145px] wrap-anywhere">
            <strong className="font-[610]">
              {date(r.start)} –{" "}
              {date(r.end, { day: "numeric", month: "short", year: "numeric" })}
            </strong>
            <p className="text-muted-foreground text-[13px]">
              {r.reason || "No reason provided"}
            </p>
          </div>
          <Status status={r.status} />
          {manager && r.own && r.status === "pending" && (
            <p className="text-muted-foreground text-[13px]">
              Another reviewer must decide your request.
            </p>
          )}
          {manager && !r.own && r.status === "pending" && (
            <div className="line flex items-center gap-[9px] flex-wrap">
              {["approve", "reject"].map((a) => (
                <form
                  key={a}
                  method="post"
                  action={"/leave/" + r.id + "/" + a + "/"}
                  onSubmit={(e) => {
                    if (
                      !confirm(a.toUpperCase() + " leave for " + r.name + "?")
                    )
                      e.preventDefault();
                  }}
                >
                  {csrf}
                  <Button variant={a === "approve" ? "default" : "outline"}>
                    {a === "approve" ? (
                      <>
                        <Check />
                        Approve
                      </>
                    ) : (
                      <>
                        <X />
                        Reject
                      </>
                    )}
                  </Button>
                </form>
              ))}
            </div>
          )}
        </div>
      ))}
      {!items.length && <Empty>No matching requests.</Empty>}
    </Card>
  );
}
