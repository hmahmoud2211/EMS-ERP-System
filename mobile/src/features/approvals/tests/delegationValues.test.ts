import type { TFunction } from 'i18next';

import type { DelegationRead } from '../api/approvalsApi';
import {
  createDelegationSchema,
  delegationStatus,
  EMPTY_DELEGATION,
  toDelegationBody,
} from '../utils/delegationValues';

const t = ((key: string) => key) as unknown as TFunction;

describe('a delegation’s days', () => {
  it('run from the first midnight to the one after the last day, in the user’s time zone', () => {
    const values = {
      ...EMPTY_DELEGATION,
      delegate_user_id: 'u-2',
      days: { start: '2026-12-20', end: '2026-12-24' },
    };
    expect(toDelegationBody(values, 'Africa/Cairo')).toEqual({
      delegator_user_id: null,
      delegate_user_id: 'u-2',
      starts_at: '2026-12-19T22:00:00.000Z',
      ends_at: '2026-12-24T22:00:00.000Z',
      request_type_id: null,
    });
  });

  it('need a delegate, and an end that isn’t before the start', () => {
    const issues = (days: { start: string | null; end: string | null }) =>
      createDelegationSchema(t)
        .safeParse({ ...EMPTY_DELEGATION, days })
        .error?.issues.map(({ path, message }) => `${path.join('.')}: ${message}`);
    expect(issues({ start: null, end: null })).toEqual([
      'delegate_user_id: validation.required',
      'days.start: validation.required',
    ]);
    expect(issues({ start: '2026-12-20', end: '2026-12-19' })).toContain(
      'days.end: validation.dateOrder',
    );
  });

  it('say whether it runs', () => {
    const delegation = {
      starts_at: '2026-12-20T00:00:00Z',
      ends_at: '2026-12-25T00:00:00Z',
      revoked_at: null,
    } as DelegationRead;
    const at = (day: string) => delegationStatus(delegation, new Date(`2026-12-${day}T00:00:00Z`));
    expect([at('19'), at('20'), at('24'), at('25')]).toEqual([
      'upcoming',
      'running',
      'running',
      'ended',
    ]);
    const revoked = { ...delegation, revoked_at: '2026-12-21T00:00:00Z' };
    expect(delegationStatus(revoked, new Date('2026-12-22T00:00:00Z'))).toBe('ended');
  });
});
