import { useState } from 'react';

export interface FakeSharedValue<Value> {
  value: Value;
  get: () => Value;
  set: (next: Value | ((current: Value) => Value)) => void;
  modify: (change?: (current: Value) => Value) => void;
  addListener: (id: number, listener: (value: Value) => void) => void;
  removeListener: (id: number) => void;
  _isReanimatedSharedValue: true;
}

function sharedValue<Value>(init: Value): FakeSharedValue<Value> {
  const listeners = new Map<number, (value: Value) => void>();
  let current = init;
  const change = (next: Value) => {
    current = next;
    listeners.forEach((listener) => listener(next));
  };
  return {
    get value() {
      return current;
    },
    set value(next: Value) {
      change(next);
    },
    get: () => current,
    set: (next) =>
      change(typeof next === 'function' ? (next as (value: Value) => Value)(current) : next),
    modify: (modifier) => change(modifier ? modifier(current) : current),
    addListener: (id, listener) => {
      listeners.set(id, listener);
    },
    removeListener: (id) => {
      listeners.delete(id);
    },
    _isReanimatedSharedValue: true,
  };
}

/** Reanimated's mock makes a new value on every render, without listeners (4.7.1); gesture
 * handler's swipeable needs one that stays, as on a device. */
export function useFakeSharedValue<Value>(init: Value): FakeSharedValue<Value> {
  const [value] = useState(() => sharedValue(init));
  return value;
}
