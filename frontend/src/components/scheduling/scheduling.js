// Times are epoch seconds. Day strings are dates in the organization's timezone.
export const weeklyHours = (p) => p.busy.reduce((sum, row) => sum + row[3], 0);
export const vacancy = (s) => Math.max(0, s.required - s.staff.length);
export const duration = (s) => s.end - s.start;
export const leaveOn = (person, day, last = day) =>
  person.leave.find(
    ([a, b, status]) => status === "approved" && a <= last && b >= day,
  ) || person.leave.find(([a, b]) => a <= last && b >= day);

export function conflict(person, slot, rest, removed = null) {
  if (!person.eligible) return "Inactive or different job title";
  if (slot.staff.includes(person.id)) return "Already assigned to this shift";
  if (leaveOn(person, slot.day, slot.last)?.[2] === "approved")
    return "Approved leave overlaps this shift";
  let hours = duration(slot) / 3600;
  for (const [id, start, end, h] of person.busy) {
    if (id === removed) continue;
    const gap = Math.max(slot.start - end, start - slot.end);
    if (gap < 0) return "Overlaps another shift";
    if (gap < rest * 3600) return "Less than " + rest + " hours of rest";
    hours += h;
  }
  if (hours > person.cap + 1e-8)
    return (
      "Weekly limit exceeded (" +
      Number(hours.toFixed(2)) +
      " / " +
      person.cap +
      " h)"
    );
  return "";
}

export function preview(board, source, person, day, occupied = null) {
  const { slot, owner } = source;
  const swap = !!(occupied && owner && person && occupied.id !== slot.id);
  let dest = slot;
  if (!person) {
    if (!owner || day !== slot.day)
      return { error: "Release a shift in its own day column" };
    return {
      label: "Release " + owner.name + " · one slot will reopen",
      destination: slot.id,
      target: null,
      swap: false,
    };
  }
  if (person.id === owner?.id && (swap || day === slot.day))
    return { error: "Select another employee" };
  if (swap) dest = occupied;
  else if (day !== slot.day) {
    if (!owner) return { error: "Fill this opening in its own day column" };
    dest = board.slots.find(
      (s) =>
        s.day === day &&
        s.clock === slot.clock &&
        duration(s) === duration(slot) &&
        vacancy(s) &&
        !s.staff.includes(person.id),
    );
    if (!dest) return { error: "No matching open shift on this date" };
  }
  const issue = conflict(
    person,
    swap ? slot : dest,
    board.rest,
    swap ? dest.id : person.id === owner?.id ? slot.id : null,
  );
  if (issue) return { error: person.name + " · " + issue };
  if (swap) {
    const other = conflict(owner, dest, board.rest, slot.id);
    if (other) return { error: owner.name + " · " + other };
  }
  const label = swap
    ? "Swap " + owner.name + " and " + person.name
    : dest !== slot
      ? "Move to " + person.name + " · original slot will reopen"
      : (owner ? "Reassign to " : "Assign to ") + person.name;
  return { label, destination: dest.id, target: person.id, swap };
}
