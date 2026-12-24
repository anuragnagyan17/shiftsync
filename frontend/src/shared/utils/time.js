export function duration(value) {
  const n = Math.max(0, Math.floor(value));
  return [Math.floor(n / 3600), Math.floor(n / 60) % 60, n % 60]
    .map((x) => String(x).padStart(2, "0"))
    .join(":");
}
export function plus(day, n) {
  const value = new Date(day + "T00:00:00Z");
  value.setUTCDate(value.getUTCDate() + n);
  return value.toISOString().slice(0, 10);
}
export const format = (iso, opts = {}) =>
  new Date(iso).toLocaleString("en-GB", { timeZone: "Asia/Kolkata", ...opts });
export const stamp = (iso) =>
  format(iso, {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
export function byDay(week, rows, now) {
  return Array.from({ length: 7 }, (_, i) => {
    const day = plus(week, i);
    const a = Date.parse(day + "T00:00:00+05:30");
    const b = a + 86400000;
    const seconds = rows.reduce(
      (sum, r) =>
        sum +
        Math.max(
          0,
          Math.floor(
            (Math.min(b, Date.parse(r.ended || now)) -
              Math.max(a, Date.parse(r.started))) /
              1000,
          ),
        ),
      0,
    );
    return { day, seconds };
  });
}
