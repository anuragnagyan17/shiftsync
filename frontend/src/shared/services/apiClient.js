import { d } from "../workspace.jsx";

export async function request(path, body) {
  const res = await fetch("/api/" + path, {
    method: body ? "POST" : "GET",
    cache: "no-store",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
      "X-CSRFToken": d.csrf,
      "X-Organization-ID": String(d.org),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => null);
  if (!res.ok || !data)
    throw Error(
      data?.detail ||
        "Unable to update. Check your connection and reload this workspace.",
    );
  return data;
}
