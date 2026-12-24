export const money = (n) =>
  (n / 100).toLocaleString("en-IN", { style: "currency", currency: "INR" });
