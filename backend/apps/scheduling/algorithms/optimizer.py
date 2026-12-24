"""CP-SAT maximizes coverage first, then minimizes within-role weekly spreads."""
from collections import defaultdict
from datetime import timedelta
from time import perf_counter

from django.utils import timezone

from apps.scheduling.services import candidates, greedy, is_night, load_problem, summarize, week_key

MAX_CHOICES = 6000
TIME_LIMIT = 2.0
HOUR = 3_600_000_000
WEIGHTS = (1, 240, 120)  # Minutes per hour-spread minute, night and weekend spread.


def micros(duration):
    return duration // timedelta(microseconds=1)


def features(s):
    return (micros(s.end-s.start), int(is_night(s)), int(timezone.localdate(s.start).weekday() >= 5))


def groups(p):
    roles = defaultdict(list)
    for e in p.people:
        roles[e.role_id].append(e)
    for role, week in sorted({(s.role_id, week_key(s)) for s in p.shifts}):
        if roles[role]:
            yield week, roles[role]


def workloads(p, choices):
    """Same linear expressions for solver variables and measured assignments."""
    values = defaultdict(lambda: [0, 0, 0])
    def add(s, eid, flag):
        row = values[eid, week_key(s)]
        for i, coefficient in enumerate(features(s)):
            row[i] += coefficient * flag
    for eid, shifts in p.fixed.items():
        for s in shifts:
            add(s, eid, 1)
    for s, e, flag in choices:
        add(s, e.pk, flag)
    return values


def spreads(p, chosen):
    values = workloads(p, ((s, e, 1) for s, e in chosen))
    result = [0, 0, 0]
    for week, people in groups(p):
        for i in range(3):
            nums = [values[e.pk, week][i] for e in people]
            if i == 0:
                nums = [n // 60_000_000 for n in nums]
            result[i] += max(nums)-min(nums)
    return result


def score(p, chosen):
    return (len(chosen), -sum(a*b for a, b in zip(WEIGHTS, spreads(p, chosen))))


def optimize(p, baseline, seconds=TIME_LIMIT):
    if all(s.required_staff <= len(p.existing.get(s.pk, ())) for s in p.shifts) and p.shifts:
        return baseline, "Already fully staffed"
    try:
        from ortools.sat.python import cp_model
    except ImportError:
        return baseline, "Greedy fallback · OR-Tools unavailable"
    if not p.shifts:
        return baseline, "Empty week"
    model = cp_model.CpModel()
    picks, intervals = defaultdict(list), defaultdict(list)
    hint = {(s.pk, e.pk) for s, e in baseline}
    choices = []
    origin = p.shifts[0].start
    for s, e in candidates(p):
        if len(choices) >= MAX_CHOICES:
            return baseline, "Greedy fallback · model size limit"
        if s.end-s.start > timedelta(hours=e.max_hours_per_week):
            continue
        flag = model.new_bool_var(f"s{s.pk}e{e.pk}")
        model.add_hint(flag, int((s.pk, e.pk) in hint))
        choices.append((s, e, flag))
        picks[s.pk].append(flag)
        intervals[e.pk].append(model.new_optional_fixed_size_interval_var(
            micros(s.start-origin), micros(s.end-s.start)+HOUR*p.rest, flag, ""))
    if not choices:
        return baseline, "No eligible slots"
    for s in p.shifts:
        if picks[s.pk]:
            model.add(sum(picks[s.pk]) <= s.required_staff-len(p.existing.get(s.pk, ())))
    for row in intervals.values():
        model.add_no_overlap(row)

    values = workloads(p, choices)
    penalties, bound = [], 0
    for wk, people in groups(p):
        rows = [[], [], []]
        max_minutes = 0
        for e in people:
            duration, nights, weekends = values[e.pk, wk]
            cap = e.max_hours_per_week * HOUR
            fixed = sum(micros(s.end-s.start) for s in p.fixed.get(e.pk, ()) if week_key(s) == wk)
            # Existing work is immutable, including any pre-existing overage.
            model.add(duration <= max(cap, fixed))
            limit = max(cap, fixed)//60_000_000
            max_minutes = max(max_minutes, limit)
            minutes = model.new_int_var(0, limit, "")
            model.add_division_equality(minutes, duration, 60_000_000)
            for row, item in zip(rows, (minutes, nights, weekends)):
                row.append(item)
        for i, row in enumerate(rows):
            if len(row) < 2:
                continue
            upper = max_minutes if i == 0 else len(p.shifts)+max(len(p.fixed.get(e.pk, ())) for e in people)
            high, low = model.new_int_var(0, upper, ""), model.new_int_var(0, upper, "")
            model.add_max_equality(high, row)
            model.add_min_equality(low, row)
            penalties.append(WEIGHTS[i]*(high-low))
            bound += WEIGHTS[i]*upper
    filled = sum(v for _, _, v in choices)
    model.add(filled >= len(baseline))
    # One extra filled slot outweighs every possible fairness penalty combined.
    model.maximize((bound+1)*filled - sum(penalties))
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.max_time_in_seconds = seconds
    solver.parameters.random_seed = 42
    status = solver.solve(model)
    if status == cp_model.MODEL_INVALID:
        raise ValueError(model.validate())
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return baseline, "Greedy fallback · no solution in time"
    proposed = [(s,e) for s,e,v in choices if solver.value(v)]
    if score(p, proposed) < score(p, baseline):
        return baseline, "Greedy fallback · better baseline"
    return proposed, "Optimal" if status == cp_model.OPTIMAL else "Feasible · time limit"


def metrics(p, chosen, name, status, elapsed):
    result = summarize(p, chosen, name, status)
    minutes, nights, weekends = spreads(p, chosen)
    return dict(algorithm=name, status=status, filled=result.filled_slots, total=result.total_slots,
                hours_gap=round(minutes/60, 2), nights_gap=nights, weekend_gap=weekends,
                penalty=minutes+240*nights+120*weekends, runtime_ms=round(elapsed*1000, 2))


def benchmark(start, end, org, replace=True):
    return compare(load_problem(start, end, org, replace), replace)


def compare(p, replace=True):
    start_time = perf_counter()
    baseline = greedy(p)
    elapsed = perf_counter()-start_time
    timer = perf_counter()
    optimized, status = optimize(p, baseline)
    running = elapsed+perf_counter()-timer
    return dict(employees=len(p.people), shifts=len(p.shifts), replace=replace, revision=p.revision,
                greedy=metrics(p, baseline, "greedy", "Baseline", elapsed),
                optimized=metrics(p, optimized, "optimized", status, running))
