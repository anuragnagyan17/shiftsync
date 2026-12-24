import { test } from "node:test";
import assert from "node:assert/strict";
import { calculate, csv } from "./pay.js";
test("weekly overtime uses the full premium rate", () => {
  const p = calculate({ worked: [144000, 7200] }, "250", "40", "1.50");
  assert.deepEqual([p.base, p.extra, p.gross], [1000000, 75000, 1075000]);
});
test("round half paise up per component", () =>
  assert.equal(calculate({ worked: [1800] }, "0.01", "1", "1").gross, 1));
test("reject invalid rates and rules", () => {
  for (const v of ["", "-1", "Infinity", "1.222", "1e3"])
    assert.equal(calculate({ worked: [] }, v, "40", "1"), null);
  assert.equal(calculate({ worked: [] }, "10", "169", "1"), null);
  assert.equal(calculate({ worked: [] }, "10", "40", "0"), null);
});
test("CSV escapes quotes and neutralizes formulas", () =>
  assert.equal(csv([[" =1", 'X"Y']]), '\ufeff"\' =1","X""Y"'));
