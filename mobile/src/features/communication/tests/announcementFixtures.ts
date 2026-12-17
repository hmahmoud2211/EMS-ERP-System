import { syntheticBootstrap, syntheticUser } from '@tests/utils/bootstrap';
import type { MockAnswer } from '@tests/utils/mockTransport';

import type { AnnouncementItem, AnnouncementRead } from '../api/announcementsApi';

// Synthetic announcements of a synthetic company (Rule §25), read in Cairo on 16 December 2026.
export const NOW = new Date('2026-12-16T09:00:00Z');
const STAMPS = { created_at: '2026-12-13T08:00:00Z', updated_at: '2026-12-13T08:00:00Z' };

export const ENGINEERING = {
  id: 'd-eng',
  code: 'ENG',
  name_en: 'Engineering',
  name_ar: 'الهندسة',
  status: 'active' as const,
};

export const READER = { 'communication.announcements.view': 'organization' };
export const WRITER = {
  ...READER,
  'communication.announcements.publish': 'organization',
  'organizations.view': 'organization',
};
export const DEPARTMENT_WRITER = {
  ...WRITER,
  'communication.announcements.publish': 'department',
};

/** Somebody in Cairo with these grants, in this language. */
export function person(
  permissions: Record<string, string> = READER,
  modules: readonly string[] = ['communication', 'organizations'],
): MockAnswer {
  return {
    status: 200,
    data: syntheticBootstrap({
      permissions,
      modules: [...modules],
      feature_flags: Object.fromEntries(modules.map((id) => [`module.${id}`, true])),
      user: syntheticUser({ timezone: 'Africa/Cairo' }),
    }),
  };
}

export function announcement(overrides: Partial<AnnouncementRead> = {}): AnnouncementRead {
  return {
    id: 'a-1',
    title_en: 'Office closed on Sunday (synthetic)',
    title_ar: 'المكتب مغلق يوم الأحد (تجريبي)',
    body_en: 'The synthetic office is closed.',
    body_ar: 'المكتب التجريبي مغلق.',
    department: null,
    status: 'published',
    published_at: '2026-12-14T09:00:00Z',
    published_by: { id: 'u-dana', email: 'dana@example.test', display_name: 'Dana (synthetic)' },
    expires_on: '2026-12-20',
    version: 2,
    ...STAMPS,
    files: [],
    can_manage: false,
    ...overrides,
  };
}

export const DRAFT = announcement({
  status: 'draft',
  published_at: null,
  published_by: null,
  can_manage: true,
});

export function listed(item: AnnouncementRead): AnnouncementItem {
  const {
    body_en: _en,
    body_ar: _ar,
    published_by: _by,
    files: _files,
    can_manage: _can,
    ...rest
  } = item;
  return rest;
}
