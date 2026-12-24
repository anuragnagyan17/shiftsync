import { NativeSelect } from "../../shared/ui/select.jsx";
import { Input } from "../../shared/ui/input.jsx";
import { Button } from "../../shared/ui/button.jsx";
import React from "react";
import { useRef, useState } from "react";
import {
  AlertCircle,
  LoaderCircle,
  ShieldCheck,
  WandSparkles,
  X,
} from "lucide-react";
import { csrf, d, date, week } from "../../shared/workspace.jsx";
import { Comparison } from "./Comparison.jsx";

export function Generate({ day, disabled }) {
  const dialog = useRef(null),
    seq = useRef(0);
  const [method, choose] = useState("optimized"),
    [keep, setKeep] = useState(false),
    [data, setData] = useState(null),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [saving, setSaving] = useState(false);
  async function compare(preserve) {
    const token = ++seq.current;
    setBusy(true);
    setError("");
    setData(null);
    try {
      const res = await fetch("/api/roster/benchmark/", {
        method: "POST",
        headers: {
          "X-CSRFToken": d.csrf,
          "X-Organization-ID": String(d.org),
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: JSON.stringify({ from_date: week, days: 7, replace: !preserve }),
      });
      if (!res.ok) throw Error();
      const report = await res.json();
      if (seq.current === token) setData(report);
    } catch {
      if (seq.current === token)
        setError("Comparison unavailable. Refresh the page or try again.");
    } finally {
      if (seq.current === token) setBusy(false);
    }
  }
  function open() {
    dialog.current.showModal();
    setSaving(false);
    choose("optimized");
    setKeep(false);
    compare(false);
  }
  return (
    <>
      <Button
        variant="default"
        type="button"
        disabled={disabled}
        onClick={open}
      >
        <WandSparkles />
        Generate roster
      </Button>
      <dialog
        ref={dialog}
        aria-labelledby="opt-title"
        className="optimizer bg-card [border:1px_solid_var(--line)] rounded-[21px] text-foreground [width:min(540px,_94vw)] max-h-[92dvh] overflow-auto p-[25px] [box-shadow:0_22px_70px_#10153435] backdrop:bg-[#11152c80] backdrop:[backdrop-filter:blur(3px)] [&_h2]:text-[22px] [&_h2]:tracking-[-0.04em] [&_input[type=checkbox]]:[accent-color:var(--primary)] [&_input[type=checkbox]]:w-[17px] [&_input[type=checkbox]]:h-[17px] [&_input[type=checkbox]]:min-h-[0] [&_input[type=checkbox]]:m-0 [&_input[type=checkbox]]:flex-none [&_summary]:text-[13px] [&_summary]:text-muted-foreground [&_details_p]:mt-[8px] [&_form_button]:w-full [&_form_button]:min-h-[44px] max-[550.01px]:p-[16px]"
        onCancel={(e) => {
          if (saving) e.preventDefault();
        }}
      >
        <div className="between flex items-center justify-between flex-wrap gap-[14px]">
          <div>
            <h2
              className="text-[17px] tracking-[-0.03em] font-[650]"
              id="opt-title"
            >
              Compare schedules
            </h2>
            <p className="text-muted-foreground [header_&]:mt-[5px] [header_&]:text-[14px] text-[13px]">
              {date(week)} – {date(d.days[6])} · All job titles
            </p>
          </div>
          <Button
            disabled={saving}
            aria-label="Close comparison"
            onClick={() => dialog.current.close()}
          >
            <X />
          </Button>
        </div>
        <label className="protect flex items-center font-[570] text-[13px] gap-[9px] my-[18px] mx-0">
          <Input
            type="checkbox"
            checked={keep}
            disabled={busy || saving}
            onChange={(e) => {
              setKeep(e.target.checked);
              compare(e.target.checked);
            }}
          />
          Keep existing assignments and fill gaps only
        </label>
        <div aria-live="polite">
          {busy && (
            <div className="waiting flex gap-[10px] items-center text-[13px] my-[14px] mx-0 bg-secondary p-[13px] rounded-[12px] text-accent min-h-[165px] justify-center [&_svg]:animate-[spin_1.2s_linear_infinite]">
              <LoaderCircle />
              Comparing the same shifts and staff…
            </div>
          )}
          {error && (
            <div className="line flex items-center gap-[9px] flex-wrap">
              <p className="text-muted-foreground [header_&]:mt-[5px] [header_&]:text-[14px] text-[13px]">
                {error}
              </p>
              <Button onClick={() => compare(keep)}>Retry</Button>
            </div>
          )}
          {data && <Comparison data={data} />}
        </div>
        <form
          action="/roster/generate/"
          method="post"
          onSubmit={(e) => {
            if (
              saving ||
              (!keep &&
                !confirm(
                  "Replace all assignments across every job title for this week, including manual edits?",
                ))
            ) {
              e.preventDefault();
              return;
            }
            setSaving(true);
          }}
        >
          {csrf}
          <Input type="hidden" name="revision" value={data?.revision || ""} />
          <Input type="hidden" name="week" value={week} />
          <Input type="hidden" name="mode" value={keep ? "keep" : "replace"} />
          {d.page === "dashboard" && (
            <>
              <Input type="hidden" name="next" value="dashboard" />
              <Input type="hidden" name="day" value={day || week} />
            </>
          )}
          <label className="choose flex items-center font-[570] text-[13px] gap-[9px] my-[18px] mx-0 justify-between max-[550.01px]:flex-wrap">
            Scheduling method
            <NativeSelect
              name="algorithm"
              value={method}
              onChange={(e) => choose(e.target.value)}
            >
              <option value="optimized">Google OR-Tools</option>
              <option value="greedy">Greedy</option>
            </NativeSelect>
          </label>
          <p className="text-muted-foreground explain flex gap-[10px] items-center text-[13px] my-[14px] mx-0">
            {keep ? <ShieldCheck /> : <AlertCircle />}
            {keep
              ? "Existing assignments stay fixed. Only vacancies will be filled."
              : "Generating replaces manual edits. Comparing makes no changes."}
          </p>
          <Button
            variant="default"
            disabled={disabled || busy || saving || !data}
          >
            <WandSparkles />
            {saving
              ? "Generating…"
              : keep
                ? "Fill open slots"
                : "Generate with " +
                  (method === "optimized" ? "OR-Tools" : "greedy")}
          </Button>
        </form>
      </dialog>
    </>
  );
}
