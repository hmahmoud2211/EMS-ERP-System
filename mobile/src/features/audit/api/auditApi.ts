import { apiClient, resourceApi, type Schema } from '@/api';

export type AuditEventListItem = Schema<'AuditEventListItem'>;
export type AuditEventRead = Schema<'AuditEventRead'>;
export type ChainVerification = Schema<'ChainVerification'>;
export type LoginEventRead = Schema<'LoginEventRead'>;
export type SecurityEventRead = Schema<'SecurityEventRead'>;

// The trail is append-only (DATABASE_SCHEMA §6): read, newest first, and never written here.
type ReadOnly<ListItem, Read> = ReturnType<typeof resourceApi<ListItem, Read, never, never>>;

/** The audit trail (`audit.view`), with its hash-chain check (PERMISSIONS §4.4). */
export const auditEventsApi: ReadOnly<AuditEventListItem, AuditEventRead> & {
  verifyChain: () => Promise<ChainVerification>;
} = {
  ...resourceApi<AuditEventListItem, AuditEventRead, never, never>('/audit-events', '-occurred_at'),
  /** Recomputes the organization's chains; a break is recorded as a critical security event. */
  async verifyChain() {
    const { data } = await apiClient.post<ChainVerification>('/audit-events/actions/verify-chain');
    return data;
  },
};

/** Sign-ins, failures, and sign-outs (`audit.login_history.view`). */
export const loginEventsApi = resourceApi<LoginEventRead, LoginEventRead, never, never>(
  '/login-events',
  '-occurred_at',
);

/** Security alerts, such as a reused token (`audit.security_events.view`). */
export const securityEventsApi = resourceApi<SecurityEventRead, SecurityEventRead, never, never>(
  '/security-events',
  '-occurred_at',
);
