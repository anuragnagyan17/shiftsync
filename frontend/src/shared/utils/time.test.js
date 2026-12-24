import { test } from "node:test";
import assert from "node:assert/strict";
import { duration, byDay, plus } from "./time.js";
test("team totals do not wrap after 24 hours", () =>
  assert.equal(duration(90001), "25:00:01"));
test("week navigation crosses New Year", () =>
  assert.equal(plus("2026-12-28", 7), "2027-01-04"));
test("split overnight shifts by local midnight", () => {
  const rows = [
    {
      started: "2026-12-28T23:00:00+05:30",
      ended: "2026-12-29T02:30:00+05:30",
    },
  ];
  assert.deepEqual(
    byDay("2026-12-28", rows).map((d) => d.seconds),
    [3600, 9000, 0, 0, 0, 0, 0],
  );
});
test("count only open time inside the selected week", () => {
  const rows = [{ started: "2026-12-27T22:00:00+05:30", ended: null }];
  assert.equal(
    byDay("2026-12-28", rows, "2026-12-28T02:00:00+05:30")[0].seconds,
    7200,
  );
});
