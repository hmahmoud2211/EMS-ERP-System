import { useEffect, useState } from 'react';

const MINUTE_MS = 60_000;

/** The time now, in ms, kept up to the minute while `running`. */
export function useMinute(running: boolean): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!running) return;
    const timer = setInterval(() => setNow(Date.now()), MINUTE_MS);
    return () => clearInterval(timer);
  }, [running]);
  return now;
}
