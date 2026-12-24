import { Card } from "../../shared/ui/card.jsx";
import { Button } from "../../shared/ui/button.jsx";
import React from "react";
import { createPortal } from "react-dom";
import { useEffect, useRef, useState } from "react";
import {
  Bell,
  CalendarCheck2,
  CalendarClock,
  CheckCheck,
  Clock3,
  X,
} from "lucide-react";
import { stamp } from "../../shared/utils/time.js";
import { d } from "../../shared/workspace.jsx";
import { request } from "../../shared/services/apiClient.js";

export function Inbox({ desktop }) {
  const [feed, setFeed] = useState({ items: [], unread: 0 }),
    [error, setError] = useState(""),
    [toast, show] = useState(null),
    [live, setLive] = useState(false);
  const dialog = useRef(null),
    latest = useRef(null),
    sequence = useRef(0);
  async function reload(body) {
    const token = ++sequence.current;
    try {
      const data = await request("notifications/", body);
      if (token !== sequence.current) return;
      const first = data.items[0];
      if (
        first &&
        !first.read &&
        latest.current !== null &&
        first.id > latest.current &&
        !dialog.current?.open
      )
        show(first);
      latest.current = first?.id || 0;
      setFeed(data);
      setError("");
    } catch (e) {
      setError(e.message);
    }
  }
  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => show(null), 5500);
    return () => clearTimeout(timer);
  }, [toast]);
  useEffect(() => {
    if (!d.org) return;
    let connected = false;
    const sync = () => {
      reload();
      window.dispatchEvent(new Event("shiftsync-refresh"));
    };
    const source = window.EventSource
      ? new EventSource("/api/notifications/stream/?org=" + d.org)
      : null;
    if (source) {
      source.onopen = () => {
        connected = true;
        setLive(true);
      };
      source.onmessage = sync;
      source.onerror = () => {
        connected = false;
        setLive(false);
      };
    }
    reload();
    const timer = setInterval(() => {
      if (!connected && !document.hidden) sync();
    }, 10000);
    const resume = () => {
      if (!document.hidden) sync();
    };
    document.addEventListener("visibilitychange", resume);
    return () => {
      source?.close();
      clearInterval(timer);
      document.removeEventListener("visibilitychange", resume);
    };
  }, []);
  function open() {
    show(null);
    dialog.current.showModal();
    reload();
  }
  const button = (
    <Button
      type="button"
      className="quiet bell [border:0] p-0 bg-transparent text-muted-foreground relative w-full justify-start gap-[9px] py-0 px-[12px] text-[14px] [&_b]:ml-auto [&_b]:py-[1px] [&_b]:px-[6px] [&_b]:text-[11px] [&_b]:rounded-[20px] [&_b]:bg-primary [&_b]:text-white"
      aria-label={"Notifications, " + feed.unread + " unread"}
      onClick={open}
    >
      <Bell />
      <span>Notifications</span>
      {feed.unread > 0 && <b>{feed.unread}</b>}
    </Button>
  );
  return (
    <>
      {desktop &&
        createPortal(
          <div className="desktop-bell max-[1020.01px]:hidden">{button}</div>,
          desktop,
        )}
      <div className="phone-bell hidden max-[1020.01px]:block max-[1020.01px]:absolute max-[1020.01px]:top-[14px] max-[1020.01px]:right-[76px] max-[1020.01px]:z-[8] max-[1020.01px]:[&_span]:hidden max-[1020.01px]:[&_.bell]:py-0 max-[1020.01px]:[&_.bell]:px-[8px] max-[1020.01px]:[&_.bell]:gap-[4px]">
        {button}
      </div>
      {toast && (
        <Button
          className="[border:1px_solid_var(--line)] toast fixed right-[18px] bottom-[20px] [max-width:min(380px,_92vw)] bg-foreground text-card [box-shadow:0_12px_35px_#10153033] z-[30] p-[17px] text-left [&:hover:not(:disabled)]:text-card"
          role="status"
          onClick={open}
        >
          <Bell />
          {toast.text}
        </Button>
      )}
      <Card
        as="dialog"
        className="inbox [width:min(490px,_94vw)] max-h-[84dvh] overflow-auto text-foreground [box-shadow:0_14px_54px_#16113533] backdrop:bg-[#14182e73] backdrop:[backdrop-filter:blur(3px)]"
        ref={dialog}
        aria-label="Notifications"
      >
        <div className="between flex items-center justify-between flex-wrap gap-[14px]">
          <div>
            <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
              Notifications
            </h2>
            <p className="text-muted-foreground text-[13px]">
              {live ? "Live updates" : "Checking every 10 seconds"} · Latest 50
            </p>
          </div>
          <Button
            aria-label="Close notifications"
            onClick={() => dialog.current.close()}
          >
            <X />
          </Button>
        </div>
        <div className="between inbox-actions flex items-center justify-between flex-wrap gap-[14px] my-[18px] mx-0">
          <strong className="font-[610]">{feed.unread} unread</strong>
          <Button
            disabled={!feed.unread}
            onClick={() => reload({ id: feed.items[0]?.id, all: true })}
          >
            <CheckCheck />
            Mark all read
          </Button>
        </div>
        {error && (
          <p className="text-muted-foreground text-[13px]" role="alert">
            {error}
          </p>
        )}
        {!feed.items.length && !error && (
          <p className="text-[13px] empty rounded-[11px] my-[12px] mx-0 text-center text-muted-foreground bg-background p-[30px]">
            No notifications yet.
          </p>
        )}
        {feed.items.map((item) => {
          const Icon = ["clock", "attendance"].includes(item.kind)
            ? Clock3
            : item.kind === "schedule"
              ? CalendarClock
              : CalendarCheck2;
          const url = {
            clock: "/attendance/",
            attendance: "/attendance/",
            request: "/leave/",
            decision: "/my-shifts/",
            schedule: "/my-shifts/",
          }[item.kind];
          return (
            <div
              key={item.id}
              className={[
                "flex gap-[10px] [border-top:1px_solid_var(--line)] p-[14px] wrap-anywhere [&.unread]:bg-secondary [&.unread]:rounded-[9px] [&_.lucide]:text-accent [&_a]:text-accent [&_a]:font-[600] [&_a]:text-[13px] [&_.line]:justify-between [&_.line]:mt-[8px] [&_button]:min-h-[25px]",
                "inbox-row " + (item.read ? "" : "unread"),
              ].join(" ")}
            >
              <Icon />
              <div className="grow [flex:1] min-w-[145px] wrap-anywhere">
                <strong className="font-[610]">{item.text}</strong>
                <p className="text-muted-foreground text-[13px]">
                  {stamp(item.created)} IST
                </p>
                <div className="line flex items-center gap-[9px] flex-wrap">
                  <a className="text-inherit no-underline" href={url}>
                    Open
                  </a>
                  {!item.read && (
                    <Button
                      variant="ghost"
                      onClick={() => reload({ id: item.id })}
                    >
                      Mark read
                    </Button>
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </Card>
    </>
  );
}
