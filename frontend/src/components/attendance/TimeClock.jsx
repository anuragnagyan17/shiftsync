import { cn } from "@/shared/utils/cn";
import { toneClasses } from "@/shared/utils/tone";
import { Button } from "../../shared/ui/button.jsx";
import { Card } from "../../shared/ui/card.jsx";
import React from "react";
import { useEffect, useRef, useState } from "react";
import { LogIn, LogOut, Timer } from "lucide-react";
import { duration, stamp } from "../../shared/utils/time.js";
import { request } from "../../shared/services/apiClient.js";
import { useUpdates } from "../notifications/useUpdates.js";

export function TimeClock() {
  const [clock, setClock] = useState(null),
    [now, setNow] = useState(Date.now()),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const sequence = useRef(0);
  async function load() {
    const token = ++sequence.current;
    try {
      const result = await request("attendance/clock/");
      if (token !== sequence.current) return;
      setClock({ ...result, offset: Date.parse(result.now) - Date.now() });
      setNow(Date.now());
      setError("");
    } catch (e) {
      setError(e.message);
    }
  }
  useUpdates(load);
  useEffect(() => {
    load();
  }, []);
  useEffect(() => {
    if (clock?.started) {
      const timer = setInterval(() => setNow(Date.now()), 1000);
      return () => clearInterval(timer);
    }
  }, [clock?.started]);
  async function punch() {
    if (!clock || busy) return;
    setBusy(true);
    setError("");
    try {
      await request("attendance/clock/", {
        action: clock.entry ? "out" : "in",
        entry: clock.entry,
      });
      window.dispatchEvent(new Event("shiftsync-refresh"));
      await load();
    } catch (e) {
      await load();
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  const on = !!clock?.entry;
  return (
    <Card className="clockbar flex items-center gap-[16px] flex-wrap mb-[20px] [border-left:4px_solid_var(--primary)]! max-[560.01px]:gap-[10px] max-[560.01px]:[&_.grow]:min-w-[calc(100%_-_60px)] max-[560.01px]:[&_.digits]:mr-auto max-[560.01px]:[&_.digits]:text-[22px]">
      <div
        className={cn(
          "tile grid place-items-center w-[43px] h-[43px] flex-none rounded-[13px] [&_.lucide]:w-[21px] [&_.lucide]:h-[21px]",
          toneClasses(on ? "mint" : "purple"),
        )}
      >
        <Timer />
      </div>
      <div className="grow [flex:1] min-w-[145px] wrap-anywhere">
        <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
          {!clock ? "Time clock" : on ? "Clocked in" : "Clocked out"}
        </h2>
        <p className="text-muted-foreground text-[13px]">
          {on
            ? stamp(clock.started) +
              " IST · " +
              (clock.scheduled ? "Scheduled" : "Unscheduled")
            : "Start a session when work begins."}
        </p>
        {error && (
          <p className="text-muted-foreground text-[13px]" role="alert">
            {error}
          </p>
        )}
      </div>
      <strong className="font-[610] digits text-[27px] tracking-[0.025em] tabular-nums">
        {on
          ? duration((now + clock.offset - Date.parse(clock.started)) / 1000)
          : "00:00:00"}
      </strong>
      {clock ? (
        <Button disabled={busy} variant="default" onClick={punch}>
          {on ? <LogOut /> : <LogIn />}
          {busy ? "Saving…" : on ? "Clock out" : "Clock in"}
        </Button>
      ) : (
        <Button onClick={load}>Refresh</Button>
      )}
    </Card>
  );
}
