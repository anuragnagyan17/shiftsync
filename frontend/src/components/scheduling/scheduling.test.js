import { test } from "node:test";
import assert from "node:assert/strict";
import { preview, conflict } from "./scheduling.js";
const hour = 3600;
const person = {
  id: 2,
  name: "Jay",
  cap: 40,
  eligible: true,
  busy: [],
  leave: [],
};
const slot = {
  id: 1,
  start: 0,
  end: hour * 8,
  day: "2027-01-04",
  last: "2027-01-04",
  staff: [1],
  required: 1,
  clock: "09:00",
};
const other = {
  ...slot,
  id: 2,
  staff: [],
  start: 24 * hour,
  end: 32 * hour,
  day: "2027-01-05",
  last: "2027-01-05",
};
const owner = { ...person, id: 1, name: "Sam", busy: [[1, 0, 8 * hour, 8]] };
const source = { slot, owner };
const board = { slots: [slot, other], rest: 11 };
test("overlap, short gap and exact rest boundary", () => {
  for (const [start, expected] of [
    [7, /Overlaps/],
    [18, /rest/],
    [19, /^$/],
  ])
    assert.match(
      conflict(
        { ...person, busy: [[3, start * hour, 24 * hour, 5]] },
        slot,
        11,
      ),
      expected,
    );
});
test("approved leave on second day of overnight shift", () => {
  const leave = [[other.day, other.day, "approved"]];
  assert.match(
    conflict({ ...person, leave }, { ...slot, last: other.day }, 11),
    /leave/,
  );
  assert.equal(
    conflict({ ...person, leave: [[slot.day, slot.day, "pending"]] }, slot, 11),
    "",
  );
});
test("weekly limit, duplicates and inactive employees", () => {
  assert.match(conflict({ ...person, cap: 7 }, slot, 11), /limit/);
  assert.match(conflict(owner, slot, 11), /Already/);
  assert.match(conflict({ ...person, eligible: false }, slot, 11), /Inactive/);
});
test("dates need matching vacancies and a move excludes the original hours", () => {
  assert.equal(
    preview(board, source, { ...owner, cap: 8 }, other.day).destination,
    other.id,
  );
  assert.match(preview(board, source, person, "2027-01-07").error, /matching/);
});
test("swap checks the employee moving in each direction", () => {
  const target = { ...other, staff: [2] };
  assert.equal(preview(board, source, person, other.day, target).swap, true);
  assert.match(
    preview(
      board,
      {
        slot,
        owner: { ...owner, leave: [[other.day, other.day, "approved"]] },
      },
      person,
      other.day,
      target,
    ).error,
    /Sam/,
  );
});
