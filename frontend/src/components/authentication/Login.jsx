import { Button } from "../../shared/ui/button.jsx";
import { Input } from "../../shared/ui/input.jsx";
import React from "react";
import { ArrowRight, Eye, EyeOff } from "lucide-react";
import { csrf, d } from "../../shared/workspace.jsx";

export function Login({ show, toggle }) {
  return (
    <form
      className="fields grid gap-[17px] [&_label]:grid [&_label]:gap-[6px] [&_label]:font-[560] [&_label]:text-[13px] [&_label]:min-w-0 [&_:is(input,textarea)]:w-full [&_:is(input,textarea)]:min-w-0 [&_:is(input,textarea)]:text-[15px] [&_:is(input,textarea)]:min-h-[44px] [&_:is(input,textarea)]:p-[10px] [&_:is(input,textarea)]:font-[400] [&_h1]:text-[36px] [&_h1]:m-0"
      method="post"
    >
      {csrf}
      <h1 className="text-[36px]! m-0! font-[710] leading-[1.23] tracking-[-0.045em] max-[520.01px]:text-[27px]">
        Welcome back
      </h1>
      <p className="text-muted-foreground text-[13px]">
        Sign in to your ShiftSync workspace.
      </p>
      {d.invalid && (
        <div
          className="notice peach p-[15px] rounded-[11px] my-[12px] mx-0 bg-warning-soft text-warning"
          role="alert"
        >
          Check your username and password and try again.
        </div>
      )}
      <Input type="hidden" name="next" value={d.next} />
      <label>
        Username
        <Input
          required
          autoComplete="username"
          name="username"
          defaultValue={d.username || ""}
        />
      </label>
      <label>
        Password
        <div className="password relative [&_button]:absolute [&_button]:right-[12px] [&_button]:top-[3px] [&_input]:pr-[45px]">
          <Input
            required
            name="password"
            autoComplete="current-password"
            type={show ? "text" : "password"}
          />
          <Button
            type="button"
            variant="ghost"
            aria-label={show ? "Hide password" : "Show password"}
            onClick={() => toggle(!show)}
          >
            {show ? <EyeOff /> : <Eye />}
          </Button>
        </div>
      </label>
      <Button variant="default">
        Log in <ArrowRight />
      </Button>
      <a className="text-inherit no-underline" href="/join/">
        Create account with invitation
      </a>
      <a className="text-inherit no-underline" href="/">
        Back to home
      </a>
    </form>
  );
}
