import type { TFunction } from 'i18next';

import { createCompleteSchema, createServiceSchema } from '../schemas/serviceSchemas';
import { isLate, isPending, lookOf } from '../utils/orders';
import { EMPTY_SERVICE, toServiceBody, toServiceValues } from '../utils/serviceValues';
import { LETTER_SERVICE } from './serviceFixtures';

const t = ((key: string) => key) as unknown as TFunction;

describe('where an order stands', () => {
  it('is waiting until somebody takes it, and over once it is done or declined', () => {
    const statuses = ['open', 'in_progress', 'done', 'declined'] as const;
    expect(statuses.map(lookOf)).toEqual(['pending', 'in_progress', 'done', 'declined']);
    expect(statuses.map(isPending)).toEqual([true, true, false, false]);
  });

  it('is late from the day after it was due, while somebody still has to do it', () => {
    const due = (status: 'open' | 'done', due_on: string | null) =>
      isLate({ status, due_on }, '2026-12-16');
    expect(due('open', '2026-12-15')).toBe(true);
    expect(due('open', '2026-12-16')).toBe(false);
    expect(due('open', null)).toBe(false);
    expect(due('done', '2026-12-15')).toBe(false);
  });
});

describe('a service in its form', () => {
  it('goes back as it came', () => {
    expect(toServiceBody(toServiceValues(LETTER_SERVICE))).toEqual({
      request_type_id: 't-letter',
      category: 'documents',
      department_id: 'd-hr',
      target_days: 2,
      active: true,
    });
    const open = { ...LETTER_SERVICE, target_days: null };
    expect(toServiceBody(toServiceValues(open)).target_days).toBeNull();
    const today = { ...LETTER_SERVICE, target_days: 0 };
    expect(toServiceBody(toServiceValues(today)).target_days).toBe(0);
  });

  it('needs its choices, and no days', () => {
    const { error } = createServiceSchema(t).safeParse(EMPTY_SERVICE);
    expect(error?.issues.map(({ path }) => path[0])).toEqual([
      'request_type_id',
      'category',
      'department_id',
    ]);
  });
});

it('a note about an order fits what the API takes', () => {
  const fits = (note: string) => createCompleteSchema(t).safeParse({ note, files: [] }).success;
  expect([fits(''), fits('n'.repeat(2000)), fits('n'.repeat(2001))]).toEqual([true, true, false]);
});
