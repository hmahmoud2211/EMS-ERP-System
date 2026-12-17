import { useSyncExternalStore } from 'react';
import { AccessibilityInfo } from 'react-native';

// One answer for the app, however many glass surfaces are on screen.
let reduced = false;
let listening: { remove: () => void } | null = null;
const listeners = new Set<() => void>();

function set(next: boolean) {
  if (next === reduced) return;
  reduced = next;
  for (const listener of listeners) listener();
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  if (!listening) {
    // iOS only; Android has no such setting, and its answer stays false.
    listening = AccessibilityInfo.addEventListener('reduceTransparencyChanged', set);
    void AccessibilityInfo.isReduceTransparencyEnabled().then(set, () => undefined);
  }
  return () => {
    listeners.delete(listener);
    if (listeners.size > 0) return;
    listening?.remove();
    listening = null;
  };
}

/** Whether the user asked their device for less transparency: glass becomes a solid surface. */
export function useReduceTransparency(): boolean {
  return useSyncExternalStore(subscribe, () => reduced);
}
