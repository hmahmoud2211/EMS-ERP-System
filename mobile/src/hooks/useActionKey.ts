import { useCallback, useRef } from 'react';

import { idempotencyHeaders, newIdempotencyKey } from '@/api';

export type ActionHeaders = Record<string, string>;

/**
 * The `Idempotency-Key` of a user's action (API_CONVENTIONS §9): sending the same thing again,
 * such as after a timeout, carries the same key, so the API runs it once. Something else, or the
 * next action after one that worked, gets a key of its own.
 */
export function useActionKey() {
  const last = useRef<{ body: string; key: string } | null>(null);
  const headersFor = useCallback((variables: unknown): ActionHeaders => {
    const body = JSON.stringify(variables) ?? '';
    if (last.current?.body !== body) last.current = { body, key: newIdempotencyKey() };
    return idempotencyHeaders(last.current.key);
  }, []);
  const done = useCallback(() => {
    last.current = null;
  }, []);
  return { headersFor, done };
}
