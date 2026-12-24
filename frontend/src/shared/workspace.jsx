import { Input } from "./ui/input.jsx";
import React from "react";

export const d = JSON.parse(
  document.getElementById("workspace-data").textContent,
);
export const date = (s, options = { day: "numeric", month: "short" }) =>
  new Date(s + "T12:00:00Z").toLocaleDateString("en-GB", {
    ...options,
    timeZone: "UTC",
  });
export const weekday = (s) => date(s, { weekday: "short" });
export const csrf = (
  <>
    <Input type="hidden" name="csrfmiddlewaretoken" value={d.csrf} />
    {d.org && <Input type="hidden" name="workspace_id" value={d.org} />}
  </>
);
export const week = d.days?.[0];
export const link = (path) =>
  path +
  (week ? "?" + (path === "/dashboard/" ? "day" : "week") + "=" + week : "");
