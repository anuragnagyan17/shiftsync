import { NativeSelect } from "../../shared/ui/select.jsx";
import { Input } from "../../shared/ui/input.jsx";
import { titles } from "../organizations/roles.js";
import React from "react";
import { useState } from "react";
import { csrf, d } from "../../shared/workspace.jsx";

export function Form({
  action,
  id,
  children,
  className = "fields grid gap-[17px] [&_label]:grid [&_label]:gap-[6px] [&_label]:font-[560] [&_label]:text-[13px] [&_label]:min-w-0 [&_:is(input,textarea)]:w-full [&_:is(input,textarea)]:min-w-0 [&_:is(input,textarea)]:text-[15px] [&_:is(input,textarea)]:min-h-[44px] [&_:is(input,textarea)]:p-[10px] [&_:is(input,textarea)]:font-[400] [&_h1]:text-[36px] [&_h1]:m-0",
  confirmText,
}) {
  return (
    <form
      className={className}
      method="post"
      action="/organizations/"
      onSubmit={(e) => {
        if (confirmText && !confirm(confirmText)) e.preventDefault();
      }}
    >
      {csrf}
      <Input type="hidden" name="action" value={action} />
      {id && <Input type="hidden" name="id" value={id} />}
      {children}
    </form>
  );
}
export function Job({ value, required }) {
  return (
    <NativeSelect
      name="job"
      aria-label="Job title"
      required={required}
      defaultValue={value || ""}
    >
      <option value="">
        {required ? "Choose a job" : "No scheduled shifts"}
      </option>
      {d.jobs.map((j) => (
        <option key={j.id} value={j.id}>
          {j.name}
        </option>
      ))}
    </NativeSelect>
  );
}
export function Access({ member }) {
  const [level, set] = useState(member?.access || "employee");
  return (
    <>
      <NativeSelect
        aria-label="Access role"
        name="access"
        value={level}
        onChange={(e) => set(e.target.value)}
      >
        {d.allowed.map((a) => (
          <option value={a} key={a}>
            {titles[a]}
          </option>
        ))}
      </NativeSelect>
      <Job
        value={member?.job}
        required={level === "employee" || !!member?.job}
      />
    </>
  );
}
