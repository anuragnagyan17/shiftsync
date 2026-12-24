export const sum = (values) => values.reduce((a, b) => a + b, 0);
export const hours = (seconds) => (seconds / 3600).toFixed(2);
export function hundredths(value, min, max) {
  if (!/^\d{1,7}(\.\d{1,2})?$/.test(value)) return null;
  const n = Math.round(Number(value) * 100);
  return n >= min * 100 && n <= max * 100 ? n : null;
}
// Each component rounds half up once per employee per week, in paise.
export function calculate(row, rate, threshold, multiplier) {
  const paise = hundredths(rate, 0, 1000000),
    limit = hundredths(threshold, 0, 168),
    factor = hundredths(multiplier, 1, 10);
  if ([paise, limit, factor].includes(null)) return null;
  const worked = sum(row.worked),
    regular = Math.min(worked, limit * 36),
    overtime = worked - regular;
  const pay = (seconds, premium) =>
    Number(
      (BigInt(seconds) * BigInt(paise) * BigInt(premium) + 180000n) / 360000n,
    );
  const base = pay(regular, 100),
    extra = pay(overtime, factor);
  return { ...row, rate, regular, overtime, base, extra, gross: base + extra };
}
export function csv(matrix) {
  return (
    "\ufeff" +
    matrix
      .map((row) =>
        row
          .map((v) => {
            const s = String(v);
            return (
              '"' +
              (/^\s*[=+@-]/.test(s) ? "'" : "") +
              s.replaceAll('"', '""') +
              '"'
            );
          })
          .join(","),
      )
      .join("\r\n")
  );
}
