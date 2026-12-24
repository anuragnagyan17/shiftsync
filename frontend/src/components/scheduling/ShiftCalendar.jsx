import { cn } from "@/shared/utils/cn";
import { toneClasses } from "@/shared/utils/tone";
import { Badge } from "../../shared/ui/badge.jsx";
import { Table } from "../../shared/ui/table.jsx";
import { Input } from "../../shared/ui/input.jsx";
import { Card } from "../../shared/ui/card.jsx";
import { Button } from "../../shared/ui/button.jsx";
import React from "react";
import { useEffect, useRef, useState } from "react";
import {
  ArrowLeftRight,
  ArrowRight,
  CalendarDays,
  CheckCircle2,
  GripVertical,
  MousePointer2,
  RefreshCw,
  Search,
  TriangleAlert,
  Undo2,
  X,
} from "lucide-react";
import {
  conflict,
  leaveOn,
  preview,
  vacancy,
  weeklyHours,
} from "./scheduling.js";
import { d, link, week, weekday } from "../../shared/workspace.jsx";
import { Avatar } from "../../shared/ui/Identity.jsx";
import { Empty, Header, Week } from "../../shared/ui/Overview.jsx";
import { Generate } from "./Generate.jsx";
import { fetchBoard, updateBoard } from "./schedulingApi.js";

const initial = d.board || {
  slots: [],
  people: [],
  total: d.total,
  filled: d.filled,
};
const isSame = (source, slot, person) =>
  source?.slot.id === slot.id && source.owner?.id === person?.id;
const hours = (v) => Number(v.toFixed(2));

const validity =
  "data-[valid=true]:cursor-pointer data-[valid=true]:text-success data-[valid=true]:bg-success-soft data-[valid=false]:cursor-not-allowed data-[valid=false]:bg-background data-[valid=false]:text-muted-foreground data-[valid=false]:hover:bg-warning-soft data-[valid=false]:hover:text-warning data-[valid=true]:hover:[outline:2px_solid_var(--green)] data-[valid=true]:hover:outline-offset-[-2px]";
const cellClasses = cn(
  "h-[66px] py-[6px] px-[4px] text-muted-foreground [border-right:1px_solid_var(--line)] [border-bottom:1px_solid_var(--line)] [&_p]:text-[11px]",
  "first:z-[1] first:pr-[15px]! first:font-[550] first:text-foreground first:min-w-[155px]",
  "last:[border-right:0] last:py-0 last:px-[7px] last:text-foreground",
  "max-[640.01px]:first:min-w-[95px] max-[640.01px]:first:w-[95px] max-[640.01px]:first:whitespace-normal max-[640.01px]:first:text-[12px] max-[640.01px]:first:p-[6px]! max-[640.01px]:first:[&_.face]:hidden max-[640.01px]:first:[&_svg]:hidden",
  validity,
);
const destinationClasses = cn(
  "destination w-full [border:0] min-h-[28px] text-[11px] p-[3px] bg-transparent text-inherit",
  validity,
);

export function Roster() {
  const [board, setBoard] = useState(initial),
    [query, search] = useState(""),
    [source, select] = useState(null);
  const [hint, setHint] = useState(null),
    [notice, notify] = useState(null),
    [saving, setSaving] = useState(false);
  const [online, setOnline] = useState(true),
    [undo, setUndo] = useState(null);
  const guard = useRef(0),
    busy = useRef(false);
  const visible = board.people.filter((p) =>
    p.name.toLowerCase().includes(query.toLowerCase()),
  );
  const open = board.slots.reduce((n, s) => n + vacancy(s), 0);
  const slots = d.days.map((day) => board.slots.filter((s) => s.day === day));
  function cancel() {
    select(null);
    setHint(null);
  }
  function begin(slot, owner) {
    select({ slot, owner });
    setHint(null);
    notify(null);
  }
  function reset(fresh, msg) {
    setBoard(fresh);
    setUndo(null);
    cancel();
    notify({ label: msg });
  }
  async function refresh(manual = false) {
    if (!d.active || busy.current) return;
    const token = ++guard.current;
    try {
      const res = await fetchBoard(board.revision);
      if (!res.ok) throw Error();
      const fresh = res.status === 204 ? null : await res.json();
      if (token !== guard.current) return;
      setOnline(true);
      if (fresh)
        reset(
          fresh,
          "Roster updated by another user. Review the latest assignments.",
        );
      else if (manual) notify({ label: "The roster is up to date." });
    } catch {
      if (token === guard.current) setOnline(false);
    }
  }
  useEffect(() => {
    if (!d.active) return;
    const tick = () => {
      if (!document.hidden) refresh();
    };
    const channel =
      typeof BroadcastChannel === "undefined"
        ? null
        : new BroadcastChannel("shiftsync-calendar-" + d.org);
    if (channel) channel.onmessage = tick;
    const timer = setInterval(tick, 10000);
    document.addEventListener("visibilitychange", tick);
    return () => {
      channel?.close();
      clearInterval(timer);
      document.removeEventListener("visibilitychange", tick);
      guard.current++;
    };
  }, [board]);
  useEffect(() => {
    function key(e) {
      if (e.key === "Escape") cancel();
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, []);
  async function save(edit, label, inverse) {
    if (busy.current) return;
    busy.current = true;
    guard.current++;
    setSaving(true);
    cancel();
    try {
      const res = await updateBoard(board.revision, edit);
      const json = await res.json();
      if (!res.ok) {
        if (json.board) {
          setBoard(json.board);
          setUndo(null);
        }
        notify({
          error:
            json.detail ||
            json[0] ||
            "Change blocked. Reload the roster and try again.",
        });
        return;
      }
      setBoard(json);
      setOnline(true);
      setUndo(inverse);
      if (typeof BroadcastChannel !== "undefined") {
        const channel = new BroadcastChannel("shiftsync-calendar-" + d.org);
        channel.postMessage("refresh");
        channel.close();
      }
      notify({ label });
    } catch {
      setOnline(false);
      notify({ error: "Could not confirm the save. Refresh before retrying." });
    } finally {
      busy.current = false;
      setSaving(false);
    }
  }
  function apply(result) {
    if (!source || busy.current) return;
    if (result.error) {
      notify(result);
      setHint(null);
      return;
    }
    const edit = {
      source: source.slot.id,
      person: source.owner?.id ?? null,
      destination: result.destination,
      target: result.target,
      swap: result.swap,
    };
    const inverse = {
      source: edit.destination,
      destination: edit.source,
      person: edit.target,
      target: edit.person,
      swap: edit.swap,
    };
    if (edit.swap) {
      inverse.source = edit.source;
      inverse.destination = edit.destination;
    }
    save(
      edit,
      edit.swap
        ? "Shifts swapped."
        : !edit.target
          ? "Slot reopened."
          : edit.source !== edit.destination
            ? "Assignment moved. Original slot reopened."
            : "Assignment saved.",
      inverse,
    );
  }
  function target(p, day, s = null) {
    if (!source) return {};
    const match = preview(board, source, p, day, s);
    return {
      "data-valid": !match.error,
      title: match.error || match.label,
      onMouseEnter: () => setHint(match),
      onFocus: () => setHint(match),
      onDragOver: (e) => {
        e.preventDefault();
        e.stopPropagation();
        e.dataTransfer.dropEffect = "move";
        setHint((old) =>
          old?.label === match.label && old?.error === match.error
            ? old
            : match,
        );
      },
      onDrop: (e) => {
        e.preventDefault();
        e.stopPropagation();
        apply(match);
      },
      onClick: (e) => {
        e.stopPropagation();
        apply(match);
      },
    };
  }
  function card(slot, owner) {
    const selected = isSame(source, slot, owner);
    const issue =
      owner &&
      conflict(
        { ...owner, busy: owner.busy.filter(([id]) => id !== slot.id) },
        { ...slot, staff: [] },
        board.rest,
      );
    const attrs =
      source && !selected && owner ? target(owner, slot.day, slot) : {};
    const validSwap =
      attrs["data-valid"] && source?.owner && source.slot.id !== slot.id;
    const time = slot.time.replace(" – ", "–");
    const who = owner?.name || "Open slot";
    return (
      <Button
        key={slot.id}
        type="button"
        className={cn(
          "flex flex-col items-start gap-[2px] py-[6px] px-[7px] rounded-[8px] [border:1px_solid_transparent] cursor-grab text-[11px] leading-[1.3] min-h-[46px] w-full tracking-[-0.02em] select-none [&_span]:flex [&_span]:items-center [&_span]:gap-[2px] [&_span]:text-[10px] [&_span]:capitalize [&_svg]:w-[12px] [&_svg]:h-[12px] [.event+&]:mt-[5px] [&:active]:cursor-grabbing [&&[aria-pressed=true]]:[outline:2px_solid_var(--primary)] [&&[aria-pressed=true]]:outline-offset-[1px] [&.vacant]:text-accent [&.vacant]:bg-card [&.vacant]:[border:1px_dashed_var(--accent)] [&.flagged]:[border:1px_solid_var(--sun)] [&.flagged]:bg-warning-soft [&.flagged]:text-warning [&[data-valid=true]]:bg-success-soft [&[data-valid=true]]:text-success [&[data-valid=true]]:[border:1px_solid_var(--green)] [&[data-valid=false]]:bg-background [&[data-valid=false]]:text-muted-foreground [&[data-valid=false]:hover]:bg-warning-soft [&[data-valid=false]:hover]:text-warning [&&[aria-pressed=true]]:bg-primary [&&[aria-pressed=true]]:text-[#fff]",
          validity,
          "event",
          owner ? toneClasses(slot.kind) : "vacant",
          issue && "flagged",
        )}
        draggable={!saving}
        disabled={saving}
        aria-pressed={selected}
        aria-label={
          who + " " + slot.day + " " + slot.time + (issue ? " " + issue : "")
        }
        data-slot={slot.id}
        data-employee={owner?.id || "open"}
        title={issue || "Drag or select " + who + " · " + slot.time}
        onDragStart={(e) => {
          e.dataTransfer.effectAllowed = "move";
          e.dataTransfer.setData("text/plain", String(slot.id));
          begin(slot, owner);
        }}
        onDragEnd={() => {
          cancel();
        }}
        onClick={(e) => {
          e.stopPropagation();
          selected ? cancel() : begin(slot, owner);
        }}
        {...attrs}
      >
        <span>
          {validSwap ? (
            <ArrowLeftRight />
          ) : issue ? (
            <TriangleAlert />
          ) : (
            <GripVertical />
          )}
          {validSwap ? "Swap" : owner ? slot.kind : vacancy(slot) + " open"}
        </span>
        <strong className="font-[610]">{time}</strong>
      </Button>
    );
  }
  const info = saving ? { label: "Saving assignment…" } : hint || notice;
  return (
    <div className="calendar max-[640.01px]:[&_.line]:gap-[5px]">
      <Header
        title="Weekly roster"
        subtitle={
          board.filled + " of " + board.total + " slots filled across all roles"
        }
      >
        <Week />
        <Generate disabled={saving || !board.total} />
      </Header>
      <Card className="max-[640.01px]:p-[12px]">
        <div className="between flex items-center justify-between flex-wrap gap-[14px]">
          <div className="line flex items-center gap-[9px] flex-wrap">
            {d.roles.map((r) => (
              <Button asChild>
                <a
                  className="button aria-[current=page]:border-transparent aria-[current=page]:text-accent aria-[current=page]:bg-secondary"
                  key={r.id}
                  aria-current={r.id === d.active ? "page" : undefined}
                  href={"?week=" + week + "&role=" + r.id}
                >
                  {r.name}
                </a>
              </Button>
            ))}
          </div>
          <div className="line flex items-center gap-[9px] flex-wrap">
            <label className="search max-[640.01px]:[&_input]:w-[125px] flex items-center gap-[9px] font-[530] text-[13px] text-inherit bg-card [border:1px_solid_var(--line)] px-[13px] py-0 rounded-[10px] min-h-[39px] [&_input]:[border:0] [&_input]:p-0 [&_input]:min-h-[34px] [&_input]:w-[150px]">
              <Search />
              <Input
                type="search"
                placeholder="Find an employee"
                aria-label="Find an employee"
                value={query}
                onChange={(e) => search(e.target.value)}
              />
            </label>
            <Button
              aria-label="Refresh calendar"
              className="sync max-[640.01px]:py-0 max-[640.01px]:px-[7px]"
              onClick={() => refresh(true)}
              disabled={!d.active || saving}
            >
              <RefreshCw />
              {online ? "Refresh" : "Retry"}
            </Button>
          </div>
        </div>
        <div
          className={[
            "flex gap-[10px] items-center min-h-[51px] py-[8px] px-[13px] [margin:17px_0_10px] bg-secondary text-accent rounded-[11px] text-[13px] font-[540] [&_span]:[flex:1] [&_button]:min-h-[30px] [&_button]:text-[12px] [&_button]:py-0 [&_button]:px-[9px] [&.ready]:bg-success-soft [&.ready]:text-success [&.blocked]:bg-warning-soft [&.blocked]:text-warning max-[640.01px]:text-[12px] sticky top-[4px] z-[6]",
            "feedback " + (info?.error ? "blocked" : info ? "ready" : ""),
          ].join(" ")}
          role="status"
          aria-live="polite"
        >
          {info?.error ? (
            <TriangleAlert />
          ) : info ? (
            <CheckCircle2 />
          ) : source ? (
            <ArrowLeftRight />
          ) : (
            <MousePointer2 />
          )}
          <span>
            {info?.error ||
              info?.label ||
              (source
                ? "Select a cell to assign, a shift to swap, or Open slots to release."
                : "Drag a shift or select it, then choose a destination. Drop on another shift to swap.")}
          </span>
          {source ? (
            <Button onClick={cancel}>
              <X />
              Cancel
            </Button>
          ) : (
            undo && (
              <Button
                disabled={saving}
                onClick={() => save(undo, "Last change undone.", null)}
              >
                <Undo2 />
                Undo
              </Button>
            )
          )}
        </div>
        {!online && (
          <p className="text-[13px] notice peach p-[15px] rounded-[11px] my-[12px] mx-0 bg-warning-soft text-warning">
            Updates paused. Check your connection and workspace, then refresh.
          </p>
        )}
        <div
          className="scroll overflow-auto max-h-[72vh] m-0 overscroll-x-contain [scroll-padding-left:165px] [scroll-padding-top:55px] max-[640.01px]:[scroll-padding-left:96px]"
          onMouseLeave={() => setHint(null)}
          onDragLeave={(e) => {
            if (!e.currentTarget.contains(e.relatedTarget)) setHint(null);
          }}
        >
          <Table
            className="border-separate [border-spacing:0] min-w-[913px]"
            aria-label="Shift calendar"
          >
            <thead>
              <tr className="print:break-inside-avoid">
                <th className="text-[11px] uppercase tracking-[0.08em] font-[620] text-muted-foreground sticky top-0 bg-card z-[2] first:z-[4] py-[12px] px-[6px] [border-bottom:1px_solid_var(--line)]">
                  Team · {visible.length}
                </th>
                {d.days.map((day) => (
                  <th
                    className="text-[11px] uppercase tracking-[0.08em] font-[620] text-muted-foreground sticky top-0 bg-card z-[2] first:z-[4] py-[12px] px-[6px] [border-bottom:1px_solid_var(--line)]"
                    key={day}
                  >
                    {weekday(day)}{" "}
                    <b className="text-foreground text-[14px] ml-[3px]">
                      {Number(day.slice(-2))}
                    </b>
                  </th>
                ))}
                <th className="text-[11px] uppercase tracking-[0.08em] font-[620] text-muted-foreground sticky top-0 bg-card z-[2] first:z-[4] py-[12px] px-[6px] [border-bottom:1px_solid_var(--line)]">
                  Hours
                </th>
              </tr>
            </thead>
            <tbody>
              <tr className="print:break-inside-avoid openrow [&_td:not([data-valid])]:bg-background! [&_td:first-child]:pl-[11px]! [&_td:first-child]:text-accent! [&_em]:text-accent [&_em]:font-[700]">
                <td className={cellClasses}>
                  <div className="person flex items-center gap-[9px]">
                    <CalendarDays />
                    Open slots{" "}
                    <em className="not-italic font-[500] ml-[5px] text-muted-foreground text-[13px]">
                      {open}
                    </em>
                  </div>
                </td>
                {d.days.map((day, i) => {
                  const release = source?.owner && source.slot.day === day;
                  return (
                    <td
                      className={cellClasses}
                      key={day}
                      {...(release ? target(null, day) : {})}
                    >
                      {release && (
                        <Button
                          className={destinationClasses}
                          {...target(null, day)}
                        >
                          Release
                        </Button>
                      )}
                      {slots[i].filter(vacancy).map((s) => card(s, null))}
                      {!release && !slots[i].some(vacancy) && "–"}
                    </td>
                  );
                })}
                <td className={cellClasses}>{open || "–"}</td>
              </tr>
              {visible.map((p) => {
                const h = hours(weeklyHours(p));
                return (
                  <tr className="print:break-inside-avoid" key={p.id}>
                    <td className={cellClasses}>
                      <div className="person flex items-center gap-[9px]">
                        <Avatar name={p.name} />
                        <div>
                          {p.name}
                          {!p.eligible && (
                            <p className="text-muted-foreground text-[13px]">
                              Review profile
                            </p>
                          )}
                        </div>
                      </div>
                    </td>
                    {d.days.map((day, i) => {
                      const shifts = slots[i].filter((s) =>
                        s.staff.includes(p.id),
                      );
                      const leave = leaveOn(p, day)?.[2];
                      const canChoose =
                        source &&
                        (source.owner?.id !== p.id || day !== source.slot.day);
                      return (
                        <td
                          className={cellClasses}
                          key={day}
                          data-person={p.id}
                          data-day={day}
                          {...(canChoose ? target(p, day) : {})}
                        >
                          {shifts.map((s) => card(s, p))}
                          {leave && (
                            <Badge className="text-[11px] my-[3px] mx-auto peach bg-warning-soft text-warning">
                              {leave === "pending" ? "Pending" : "On leave"}
                            </Badge>
                          )}
                          {canChoose && !shifts.length ? (
                            <Button
                              className={destinationClasses}
                              aria-label={"Assign to " + p.name + " " + day}
                              {...target(p, day)}
                            >
                              {preview(board, source, p, day).error
                                ? "Blocked"
                                : "Assign"}
                            </Button>
                          ) : (
                            !shifts.length && !leave && "–"
                          )}
                        </td>
                      );
                    })}
                    <td className={cellClasses}>
                      <strong
                        className={
                          h > p.cap
                            ? "font-[610] warning bg-[#ffe6ec] text-[#a12650]"
                            : "font-[610]"
                        }
                      >
                        {h}h
                      </strong>
                      <p className="text-muted-foreground text-[13px]">
                        / {p.cap}h
                      </p>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </Table>
        </div>
        {!visible.length && (
          <Empty>
            {query
              ? "No employees found."
              : "No active employees for this job."}
          </Empty>
        )}
        <div className="between foot flex items-center justify-between flex-wrap gap-[14px] mt-[17px] [&_p]:text-[12px]">
          <div className="line flex items-center gap-[9px] flex-wrap">
            {["morning", "evening", "night"].map((k) => (
              <Badge key={k} className={toneClasses(k)}>
                {k}
              </Badge>
            ))}
            <Badge className="peach bg-warning-soft text-warning">Leave</Badge>
          </div>
          <p className="text-muted-foreground text-[13px]">
            IST · {board.rest || 11}h minimum rest · Updates every 10s
          </p>
        </div>
      </Card>
      <a
        className="no-underline textlink flex items-center gap-[9px] text-[13px] font-[610] text-accent mt-[18px] hover:underline"
        href={link("/dashboard/")}
      >
        Check daily staffing <ArrowRight />
      </a>
    </div>
  );
}
