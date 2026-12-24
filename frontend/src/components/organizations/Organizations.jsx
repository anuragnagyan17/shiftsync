import { Button } from "../../shared/ui/button.jsx";
import { Badge } from "../../shared/ui/badge.jsx";
import { Input } from "../../shared/ui/input.jsx";
import { Card } from "../../shared/ui/card.jsx";
import React from "react";
import { ArrowRight, Building2, Plus } from "lucide-react";
import { d } from "../../shared/workspace.jsx";
import { Header } from "../../shared/ui/Overview.jsx";
import { active, rights } from "./roles.js";
import { Form } from "./Form.jsx";
import { Setup } from "./Setup.jsx";

export function Organizations() {
  return (
    <div className="org-page grid grid-cols-[minmax(0,_1fr)] gap-[20px] wrap-anywhere [&_header]:mb-0 [&_.splitgrid]:mb-0 [&_.splitgrid]:[align-items:start] [&_.splitgrid]:grid-cols-[repeat(auto-fit,_minmax(min(100%,_340px),_1fr))] [&_.splitgrid>.panel]:mt-0 [&_.fields_select]:min-w-0 [&_.fields_select]:max-w-[100%] [&_.line_select]:min-w-0 [&_.line_select]:max-w-[100%] [&_.fields_select]:w-full [&_code]:[user-select:all] [&_code]:bg-secondary [&_code]:text-accent [&_code]:block [&_code]:p-[8px] [&_code]:rounded-[8px] [&_code]:mt-[6px]">
      <Header
        title={active?.name || "Organizations"}
        subtitle={
          active
            ? active.access + " · " + rights[d.access]
            : "Create a workspace or enter your invitation code."
        }
      />
      {d.members && <Setup />}
      <Card>
        <h2
          className="text-[17px] tracking-[-0.03em] font-[650]"
          id="workspaces"
        >
          Your organizations
        </h2>
        {d.workspaces.map((o) => (
          <Form
            action="switch"
            key={o.id}
            className="request flex items-center gap-[18px] flex-wrap [border-top:1px_solid_var(--line)] mt-[16px] pt-[16px] [&>.person]:min-w-[190px] max-[780.01px]:gap-[10px]"
          >
            <Building2 />
            <div className="grow [flex:1] min-w-[145px] wrap-anywhere">
              <strong className="font-[610]">{o.name}</strong>
              <p className="text-muted-foreground text-[13px]">{o.access}</p>
            </div>
            <Input type="hidden" name="target" value={o.id} />
            {o.id === d.org ? (
              <Badge className="mint bg-success-soft text-success">
                Current
              </Badge>
            ) : (
              <Button>
                Switch <ArrowRight />
              </Button>
            )}
          </Form>
        ))}
      </Card>
      <div className="splitgrid grid gap-[18px] mb-[20px] grid-cols-[1.15fr_1fr] max-[780.01px]:grid-cols-[minmax(0,_1fr)] max-[780.01px]:gap-[15px]">
        <Card>
          <Form action="join">
            <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
              Join a team
            </h2>
            <label>
              Invitation code
              <Input name="code" required autoComplete="off" />
            </label>
            <Button>Join organization</Button>
          </Form>
        </Card>
        <Card>
          <Form action="create">
            <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
              Start a new workspace
            </h2>
            <label>
              Organization name
              <Input name="name" required maxLength={100} />
            </label>
            <Button>
              <Plus />
              Create organization
            </Button>
          </Form>
        </Card>
      </div>
    </div>
  );
}
