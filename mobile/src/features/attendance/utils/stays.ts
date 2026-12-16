// What a check-in takes on its way over a slow network doesn't count as waiting.
const ON_ITS_WAY_MS = 5 * 60_000;

/** Whether a check-in or check-out waited on the phone before the API had it (D-105). */
export function arrivedLate(at: string, receivedAt: string | null): boolean {
  return receivedAt !== null && Date.parse(receivedAt) - Date.parse(at) > ON_ITS_WAY_MS;
}
