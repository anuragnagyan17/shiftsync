import test from "node:test";
import assert from "node:assert/strict";
import { coverage, filterShifts } from "./coverage.js";
const shifts = [
  { date: "Mon", role: "Nurse", required: 2, missing: 1 },
  { date: "Tue", role: "Reception", required: 1, missing: 0 },
];
test("coverage weights slots, not shifts", () =>
  assert.deepEqual(coverage(shifts), {
    total: 3,
    open: 1,
    filled: 2,
    percent: 66.7,
  }));
test("empty weeks have no percentage", () =>
  assert.equal(coverage([]).percent, null));
test("role, day and shortage filters combine", () => {
  assert.deepEqual(filterShifts(shifts, "", "Nurse", true), [shifts[0]]);
  assert.deepEqual(filterShifts(shifts, "Tue", "", true), []);
  assert.deepEqual(filterShifts(shifts, "Mon", "Reception", false), []);
});
