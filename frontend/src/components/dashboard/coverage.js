export function coverage(shifts) {
  const total = shifts.reduce((sum, shift) => sum + shift.required, 0);
  const open = shifts.reduce((sum, shift) => sum + shift.missing, 0);
  return {
    total,
    open,
    filled: total - open,
    percent: total ? Math.round((1000 * (total - open)) / total) / 10 : null,
  };
}

export function filterShifts(shifts, day, role, gaps) {
  return shifts.filter(
    (s) =>
      (!day || s.date === day) &&
      (!role || s.role === role) &&
      (!gaps || s.missing > 0),
  );
}
