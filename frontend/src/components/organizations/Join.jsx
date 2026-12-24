import { Input } from "../../shared/ui/input.jsx";
import { Card } from "../../shared/ui/card.jsx";
import { Button } from "../../shared/ui/button.jsx";
import React from "react";
import { csrf, d } from "../../shared/workspace.jsx";
import { Brand } from "../../shared/ui/Identity.jsx";

export function Join() {
  return (
    <div className="public max-w-[1240px] m-auto [padding:27px_5%_65px] max-[780.01px]:[&_header_.quiet_span]:hidden max-[520.01px]:[&_.logo]:text-[18px] max-[520.01px]:[&_.logo_svg]:w-[28px] [&>h1]:[margin:60px_0_24px] [&>.button]:w-fit">
      <Brand />
      <div className="intro grid grid-cols-[1fr_1.15fr] items-center gap-[6%] [margin:7vh_0] [&_h1]:text-[clamp(42px,_5vw,_72px)] [&_h1]:leading-[1.06] [&_h1]:my-[20px] [&_h1]:mx-0 [&_h1_span]:text-accent [&_small]:text-accent [&_p]:text-[17px] [&_p]:leading-[1.7] [&_.button]:w-fit [&_.button]:mt-[24px] [&_.button]:min-h-[48px] [&_.fields]:max-w-[380px] [&_.fields]:w-full [&_.fields]:m-auto [&_.fields_p]:text-[15px] max-[780.01px]:grid-cols-[minmax(0,_1fr)] max-[780.01px]:gap-[40px] max-[780.01px]:[&_.art]:py-[15%] max-[780.01px]:[&_.art]:px-[6%] [&_.mini_.face]:w-[26px] [&_.mini_.face]:h-[26px]">
        <div>
          <h1 className="text-[31px] font-[710] leading-[1.23] tracking-[-0.045em] max-[520.01px]:text-[27px]">
            Join your team
          </h1>
          <p className="text-muted-foreground text-[13px]">
            Already signed up? Log in and enter your code under Organizations.
          </p>
          <Button asChild>
            <a className="button" href="/accounts/login/?next=/organizations/">
              Log in
            </a>
          </Button>
        </div>
        <Card
          as="form"
          className="fields grid gap-[17px] [&_label]:grid [&_label]:gap-[6px] [&_label]:font-[560] [&_label]:text-[13px] [&_label]:min-w-0 [&_:is(input,textarea)]:w-full [&_:is(input,textarea)]:min-w-0 [&_:is(input,textarea)]:text-[15px] [&_:is(input,textarea)]:min-h-[44px] [&_:is(input,textarea)]:p-[10px] [&_:is(input,textarea)]:font-[400] [&_h1]:text-[36px] [&_h1]:m-0"
          method="post"
        >
          {csrf}
          <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
            Create your account
          </h2>
          {d.errors.map((x, i) => (
            <p
              className="text-[13px] notice peach p-[15px] rounded-[11px] my-[12px] mx-0 bg-warning-soft text-warning"
              key={i}
            >
              {x}
            </p>
          ))}
          <label>
            Invitation code
            <Input name="code" required />
          </label>
          <label>
            Username
            <Input
              name="username"
              defaultValue={d.username}
              required
              autoComplete="username"
            />
          </label>
          <label>
            Password
            <Input
              type="password"
              name="password1"
              autoComplete="new-password"
              required
            />
          </label>
          <label>
            Confirm password
            <Input
              type="password"
              name="password2"
              autoComplete="new-password"
              required
            />
          </label>
          <Button variant="default">Join team</Button>
        </Card>
      </div>
    </div>
  );
}
