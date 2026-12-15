import { useEffect, useState } from 'react';

/** Search waits this long after the last keystroke (DESIGN_SYSTEM §9). */
export const SEARCH_DEBOUNCE_MS = 300;

/** `value`, once it has stopped changing for `ms` milliseconds. */
export function useDebouncedValue<Value>(value: Value, ms = SEARCH_DEBOUNCE_MS): Value {
  const [settled, setSettled] = useState(value);
  useEffect(() => {
    const timer = setTimeout(() => setSettled(value), ms);
    return () => clearTimeout(timer);
  }, [value, ms]);
  return settled;
}
