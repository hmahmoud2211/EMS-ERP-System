import { useEffect, useState } from 'react';

/** False for the first `ms` milliseconds, then true: a quick answer never flashes a skeleton. */
export function useDelayed(ms: number): boolean {
  const [elapsed, setElapsed] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setElapsed(true), ms);
    return () => clearTimeout(timer);
  }, [ms]);
  return elapsed;
}
