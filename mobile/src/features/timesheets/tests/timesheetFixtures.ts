import { syntheticApproval } from '@tests/utils/approvals';
import { syntheticBootstrap, syntheticUser } from '@tests/utils/bootstrap';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';

import type { ActivityCode } from '../api/setUpApi';
import type { EntryBody, OwnWeek, TimesheetEntry, TimesheetRead } from '../api/timesheetsApi';

// A synthetic employee's week (Rule §25), read in Cairo on Wednesday 16 December 2026. It runs
// from Sunday 13 to Saturday 19 December.
export const NOW = new Date('2026-12-16T09:00:00Z');
export const SUNDAY = '2026-12-13';
export const MONDAY = '2026-12-14';
export const TODAY = '2026-12-16';
export const SATURDAY = '2026-12-19';
export const WEEK = `/me/timesheet-weeks/${SUNDAY}`;
const STAMPS = { created_at: '2026-12-13T08:00:00Z', updated_at: '2026-12-13T08:00:00Z' };

export const ME = {
  id: 'e-me',
  employee_code: 'EMP-0001',
  full_name_en: 'Test User (synthetic)',
  full_name_ar: null,
};
export const SARA = {
  id: 'e-sara',
  employee_code: 'EMP-0002',
  full_name_en: 'Sara (synthetic)',
  full_name_ar: null,
};
export const MANAGER_GRANTS = {
  'timesheets.view': 'organization',
  'timesheets.reopen': 'organization',
  'timesheets.activities.manage': 'organization',
  'organizations.view': 'organization',
};

/** Somebody in Cairo with these grants; with none, an employee who only has their own weeks. */
export function worker(
  permissions: Record<string, string> = {},
  without: readonly string[] = [],
): MockAnswer {
  const modules = ['timesheets', 'attendance', 'approvals', 'employees', 'organizations'].filter(
    (id) => !without.includes(id),
  );
  return {
    status: 200,
    data: syntheticBootstrap({
      permissions: { 'approvals.requests.create': 'own', ...permissions },
      modules,
      feature_flags: Object.fromEntries(modules.map((id) => [`module.${id}`, true])),
      user: syntheticUser({ timezone: 'Africa/Cairo' }),
    }),
  };
}

export const DESIGN: ActivityCode = {
  id: 'a-design',
  code: 'DESIGN',
  name_en: 'Design',
  name_ar: 'تصميم',
  status: 'active',
  version: 2,
  ...STAMPS,
};
export const SITE: ActivityCode = {
  ...DESIGN,
  id: 'a-site',
  code: 'SITE',
  name_en: 'Site visit',
  name_ar: 'زيارة موقع',
};
export const CENTER = { id: 'cc-1', code: 'ENG', name_en: 'Engineering', name_ar: null };

export function entry(overrides: Partial<TimesheetEntry> = {}): TimesheetEntry {
  const { id, code, name_en, name_ar } = DESIGN;
  return {
    work_date: SUNDAY,
    activity_code: { id, code, name_en, name_ar },
    cost_center: CENTER,
    minutes: 450,
    note: null,
    ...overrides,
  };
}

export function sheet(overrides: Partial<TimesheetRead> = {}): TimesheetRead {
  const { entries = [entry()] } = overrides;
  return {
    id: 's-1',
    number: null,
    status: 'draft',
    minutes: entries.reduce((total, each) => total + each.minutes, 0),
    employee: ME,
    week_starts_on: SUNDAY,
    week_ends_on: SATURDAY,
    decided_at: null,
    version: 3,
    reopen_reason: null,
    approval: null,
    ...STAMPS,
    ...overrides,
    entries,
  };
}

/** A week as the API has it: nothing entered, or with this sheet. */
export function ownWeek(timesheet: TimesheetRead | null = null, canChange = true): OwnWeek {
  return {
    starts_on: SUNDAY,
    ends_on: SATURDAY,
    version: timesheet?.version ?? null,
    can_change: canChange,
    timesheet,
  };
}

const ACTIVITIES = [DESIGN, SITE];

/** The API of one week: it keeps the entries that are sent, and refuses an outdated version. */
export function weekServer(first: OwnWeek = ownWeek()): {
  routes: Record<string, MockHandler>;
  change: (week: OwnWeek) => void;
} {
  let week = first;
  const read: MockHandler = () => ({ status: 200, data: week });
  const save: MockHandler = ({ data }) => {
    const body = JSON.parse(String(data)) as { version: number | null; entries: EntryBody[] };
    if (body.version !== week.version) {
      return { status: 409, data: envelope('version_conflict', 'It was changed meanwhile.') };
    }
    const entries = body.entries.map((sent) => {
      const { id, code, name_en, name_ar } = ACTIVITIES.find(
        (each) => each.id === sent.activity_code_id,
      )!;
      const activity = { id, code, name_en, name_ar };
      return entry({ ...sent, activity_code: activity, cost_center: CENTER });
    });
    week = ownWeek(sheet({ entries, version: (week.version ?? 0) + 1 }));
    return { status: 200, data: week };
  };
  return {
    routes: {
      [`get ${WEEK}`]: read,
      [`get /me/timesheet-weeks/${TODAY}`]: read,
      [`put ${WEEK}`]: save,
    },
    change: (next) => (week = next),
  };
}

/** The sheet's own approval, as the engine has it. */
export const approval = (
  status: Parameters<typeof syntheticApproval>[0],
  overrides: Parameters<typeof syntheticApproval>[1] = {},
) =>
  syntheticApproval(status, {
    workflow_name_en: 'Timesheets',
    entity_type: 'timesheets.timesheet',
    entity_id: 's-1',
    reference: 'TSH-2026-00001',
    ...overrides,
  });
