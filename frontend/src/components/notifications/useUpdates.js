import { useEffect, useRef } from "react";

export function useUpdates(load) {
  const latest = useRef(load);
  latest.current = load;
  useEffect(() => {
    const update = () => latest.current();
    window.addEventListener("shiftsync-refresh", update);
    return () => window.removeEventListener("shiftsync-refresh", update);
  }, []);
}
