/**
 * Development diagnostics. Callers pass event names and codes, never user data, tokens, or
 * organization details (SECURITY §12). Release builds print nothing.
 */
export const logger = {
  warn(event: string, details: Record<string, unknown> = {}): void {
    if (__DEV__) console.warn(event, details);
  },
};
