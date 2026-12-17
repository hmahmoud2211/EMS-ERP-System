import { syntheticFile } from '@tests/utils/files';

import { AFTER_APPROVAL_ACTION } from '@/features/approvals';
import { AFTER_ATTENDANCE_CHANGE } from '@/features/attendance';
import { createI18n } from '@/localization/i18n';
import { storedUploads, uploadedIds } from '@/utils/uploads';

import {
  AFTER_BALANCE_CHANGE,
  AFTER_LEAVE_CHANGE,
  leaveCalendar,
  leaveRequests,
  ownLeaveRequests,
} from '../hooks/useLeaveQueries';
import {
  createAdjustmentSchema,
  createEntrySchema,
  createLeaveSchema,
  isDays,
  leaveField,
} from '../schemas/leaveSchemas';
import { awayByDay, type DayPart, halvesOf, partOf } from '../utils/leaveDays';
import {
  EMPTY_LEAVE,
  spanOf,
  toEntryBody,
  toLeaveBody,
  toLeaveValues,
  toPreviewBody,
} from '../utils/leaveValues';
import { ANNUAL, LEAVE, SICK } from './leaveFixtures';

const { t } = createI18n('en');
const ONE_DAY = { ...EMPTY_LEAVE, starts_on: '2026-12-20', ends_on: '2026-12-20' };
const problems = (result: { error?: { issues: { path: PropertyKey[]; message: string }[] } }) =>
  result.error?.issues.map(({ path, message }) => [path.join('.'), message]) ?? [];

describe('the parts of a day', () => {
  it.each(['full', 'morning', 'afternoon'] as DayPart[])('go to halves and back: %s', (part) => {
    expect(partOf({ starts_on: '2026-12-20', ends_on: '2026-12-20', ...halvesOf(part) })).toBe(
      part,
    );
  });

  it('are only of a single day', () => {
    expect(partOf(LEAVE)).toBeNull();
    // Away in the morning: back at midday.
    expect(halvesOf('morning')).toEqual({ starts_midday: false, ends_midday: true });
  });
});

describe('who is away by day', () => {
  const long = { id: 'a', starts_on: '2026-11-28', ends_on: '2026-12-02' };
  const short = { id: 'b', starts_on: '2026-12-02', ends_on: '2026-12-02' };
  const last = { id: 'c', starts_on: '2026-12-30', ends_on: '2027-01-04' };

  it('has a leave under each of its days, within the days asked for', () => {
    const days = awayByDay([long, short, last], '2026-12-01', '2026-12-31');
    expect([...days.keys()]).toEqual(['2026-12-01', '2026-12-02', '2026-12-30', '2026-12-31']);
    expect(days.get('2026-12-02')?.map(({ id }) => id)).toEqual(['a', 'b']);
  });
});

describe('a leave as it is sent', () => {
  const values = {
    ...ONE_DAY,
    leave_type_id: ANNUAL.id,
    ends_on: '2026-12-22',
    starts_midday: true,
  };

  it('has the halves of a type that allows them, and of no other', () => {
    expect(spanOf(values, true)).toMatchObject({ starts_midday: true, ends_midday: false });
    expect(toLeaveBody(values, [ANNUAL, SICK])).toEqual({
      leave_type_id: ANNUAL.id,
      starts_on: '2026-12-20',
      ends_on: '2026-12-22',
      starts_midday: true,
      ends_midday: false,
      reason: null,
      file_ids: [],
      request_type_id: null,
    });
    const sick = { ...values, leave_type_id: SICK.id };
    expect(toLeaveBody(sick, [ANNUAL, SICK])).toMatchObject({ starts_midday: false });
    const both = { ...values, ends_midday: true };
    expect(spanOf(both, true)).toMatchObject({ starts_midday: true, ends_midday: true });
    expect(spanOf(both, false)).toMatchObject({ starts_midday: false, ends_midday: false });
  });

  it('takes its documents along, asked for or entered', () => {
    const documents = storedUploads([syntheticFile('certificate')]);
    const papers = { ...values, documents };
    expect(toPreviewBody(papers, true, null)).toMatchObject({ has_document: true });
    expect(toLeaveBody(papers, [ANNUAL])).toMatchObject({ file_ids: ['certificate'] });
    const entry = { ...papers, employee_id: 'e-sara', reason: 'Called in' };
    expect(toEntryBody(entry, [ANNUAL])).toMatchObject({ file_ids: ['certificate'] });
  });

  it('goes by the part of its only day, whatever was switched on for several', () => {
    const day = { ...values, ends_on: '2026-12-20', day_part: 'morning' as const };
    expect(spanOf(day, true)).toMatchObject({ starts_midday: false, ends_midday: true });
    expect(spanOf({ ...day, day_part: 'full' }, true)).toMatchObject({ starts_midday: false });
  });

  it('is worked out once it has a type and its days, in order', () => {
    expect(toPreviewBody(ONE_DAY, true, null)).toBeNull();
    expect(toPreviewBody({ ...values, starts_on: null }, true, null)).toBeNull();
    expect(toPreviewBody({ ...values, ends_on: '2026-12-19' }, true, null)).toBeNull();
    expect(toPreviewBody(values, true, 'l-1')).toMatchObject({
      has_document: false,
      leave_request_id: 'l-1',
    });
  });

  it('never leaves the form without its days', () => {
    expect(() => toLeaveBody(ONE_DAY, [ANNUAL])).toThrow('incomplete');
  });

  it('names its employee where HR enters it', () => {
    const entry = { ...values, employee_id: 'e-sara', reason: 'Called in' };
    expect(toEntryBody(entry, [ANNUAL])).toMatchObject({
      employee_id: 'e-sara',
      reason: 'Called in',
      starts_midday: true,
    });
  });

  it('comes back into the form as it was asked for', () => {
    expect(toLeaveValues(LEAVE)).toEqual({
      leave_type_id: ANNUAL.id,
      starts_on: '2026-12-20',
      ends_on: '2026-12-22',
      day_part: 'full',
      starts_midday: true,
      ends_midday: false,
      documents: [],
      reason: 'A family visit',
      request_type_id: null,
    });
    const files = [syntheticFile('certificate')];
    const papers = { ...LEAVE, confidential: { reason: null, cancel_reason: null, files } };
    expect(uploadedIds(toLeaveValues(papers).documents)).toEqual(['certificate']);
    const morning = { ...LEAVE, ends_on: LEAVE.starts_on, starts_midday: false, ends_midday: true };
    expect(toLeaveValues({ ...morning, confidential: null })).toMatchObject({
      day_part: 'morning',
      reason: '',
      documents: [],
    });
  });
});

describe('the forms', () => {
  it('ask for a type and the days, in order', () => {
    const schema = createLeaveSchema(t);
    expect(problems(schema.safeParse(EMPTY_LEAVE)).map(([path]) => path)).toEqual([
      'leave_type_id',
      'starts_on',
      'ends_on',
    ]);
    const backwards = { ...ONE_DAY, leave_type_id: 'x', ends_on: '2026-12-19' };
    expect(problems(schema.safeParse(backwards)).map(([path]) => path)).toEqual(['ends_on']);
    expect(schema.safeParse({ ...ONE_DAY, leave_type_id: 'x' }).success).toBe(true);
  });

  it('ask HR for whom, why, and the days in order', () => {
    const schema = createEntrySchema(t);
    const entry = { ...ONE_DAY, leave_type_id: 'x', employee_id: null, reason: ' ' };
    expect(problems(schema.safeParse(entry)).map(([path]) => path)).toEqual([
      'employee_id',
      'reason',
    ]);
    const backwards = { ...entry, employee_id: 'e', reason: 'x', ends_on: '2026-12-19' };
    expect(problems(schema.safeParse(backwards)).map(([path]) => path)).toEqual(['ends_on']);
  });

  it('show what the API says of a file at the documents', () => {
    expect(['file_ids', 'file_ids.1', 'reason'].map(leaveField)).toEqual([
      'documents',
      'documents',
      'reason',
    ]);
  });

  it('take days to the hundredth, above zero, up to a year of them', () => {
    expect(['0.25', '21', '٢١', '366', '1.75'].filter((text) => !isDays(text))).toEqual([]);
    expect(['', '0', '-1', '1.005', '366.01', '1e2'].filter((text) => isDays(text))).toEqual([]);
    expect([isDays('0', { zero: true }), isDays('', { zero: true })]).toEqual([true, false]);
  });

  it('ask why a balance is adjusted', () => {
    const result = createAdjustmentSchema(t).safeParse({
      leave_type_id: ANNUAL.id,
      effective_on: '2026-12-16',
      direction: 'take',
      days: '0',
      reason: ' ',
    });
    expect(problems(result)).toEqual([
      ['days', 'Enter a number of days above zero, up to 366, with at most two decimals.'],
      ['reason', 'Fill in this field.'],
    ]);
  });
});

it('a leave that is sent, entered, or cancelled is news to everything that shows it', () => {
  const shown = [
    ...AFTER_BALANCE_CHANGE,
    ...AFTER_ATTENDANCE_CHANGE,
    ...AFTER_APPROVAL_ACTION,
    leaveCalendar.keys.all,
    leaveRequests.keys.all,
    ownLeaveRequests.keys.all,
  ];
  expect(AFTER_LEAVE_CHANGE).toEqual(expect.arrayContaining(shown));
});
