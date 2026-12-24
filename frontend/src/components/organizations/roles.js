import { d } from "../../shared/workspace.jsx";

export const titles = {
  owner: "Owner",
  admin: "Administrator",
  manager: "Manager",
  hr: "HR",
  employee: "Employee",
};
export const rights = {
  owner: "Manage settings, people, schedules and leave.",
  admin: "Manage people, schedules and leave.",
  manager: "Manage schedules and leave. View insights.",
  hr: "Review leave requests.",
  employee: "View your shifts and request leave.",
};
export const active = d.workspaces.find((w) => w.id === d.org);
