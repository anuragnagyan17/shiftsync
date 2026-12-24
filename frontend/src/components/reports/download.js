import { csv } from "../payroll/pay.js";

export function save(name, matrix) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([csv(matrix)], { type: "text/csv;charset=utf-8" }),
  );
  a.download = name + ".csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
