import { randomUUID } from 'expo-crypto';

export const IDEMPOTENCY_HEADER = 'Idempotency-Key';

/**
 * A key for one user action (API_CONVENTIONS §9). Create it when the action starts and send the
 * same key on every retry of it, so the API runs the action once.
 */
export function newIdempotencyKey(): string {
  return randomUUID();
}

export function idempotencyHeaders(key: string): Record<string, string> {
  return { [IDEMPOTENCY_HEADER]: key };
}
