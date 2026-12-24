import { d, week } from "../../shared/workspace.jsx";

const endpoint = "/api/roster/calendar/";
const headers = {
  "X-Organization-ID": String(d.org),
  Accept: "application/json",
};
const scope = { week, role: d.active };

export function fetchBoard(revision) {
  return fetch(endpoint + "?" + new URLSearchParams({ ...scope, revision }), {
    headers,
    cache: "no-store",
  });
}
export function updateBoard(revision, edit) {
  return fetch(endpoint, {
    method: "POST",
    headers: {
      ...headers,
      "Content-Type": "application/json",
      "X-CSRFToken": d.csrf,
    },
    body: JSON.stringify({ ...scope, revision, ...edit }),
  });
}
