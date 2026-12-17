import type { TFunction } from 'i18next';

import { createAnnouncementSchema } from '../schemas/announcementSchema';
import { standingOf, textsOf } from '../utils/announcements';
import {
  EMPTY_ANNOUNCEMENT,
  toAnnouncementBody,
  toAnnouncementValues,
} from '../utils/announcementValues';
import { announcement } from './announcementFixtures';

const t = ((key: string) => key) as unknown as TFunction;

it('an announcement is over the day after its last one', () => {
  const on = (expires_on: string | null, status: 'draft' | 'published' = 'published') =>
    standingOf({ status, expires_on }, '2026-12-16');
  expect(on('2026-12-15')).toBe('ended');
  expect(on('2026-12-16')).toBe('published');
  expect(on(null)).toBe('published');
  // A draft isn't over: nobody was told yet.
  expect(on('2026-12-15', 'draft')).toBe('draft');
});

it('its texts start with the reader’s language', () => {
  const both = announcement();
  const languages = (item: Parameters<typeof textsOf>[0], language: string) =>
    textsOf(item, language).map((text) => text.language);
  expect(languages(both, 'en')).toEqual(['en', 'ar']);
  expect(languages(both, 'ar')).toEqual(['ar', 'en']);
  const english = { ...both, title_ar: null, body_ar: null };
  expect(languages(english, 'ar')).toEqual(['en']);
  expect(textsOf(english, 'ar')[0]).toMatchObject({ title: both.title_en, body: both.body_en });
});

it('goes back as it came', () => {
  const item = announcement({ title_en: null, body_en: null });
  expect(toAnnouncementBody(toAnnouncementValues(item))).toEqual({
    title_en: null,
    body_en: null,
    title_ar: item.title_ar,
    body_ar: item.body_ar,
    department_id: null,
    expires_on: '2026-12-20',
    file_ids: [],
  });
});

describe('what is missing', () => {
  const missing = (values: Partial<typeof EMPTY_ANNOUNCEMENT>, everyone = true) =>
    createAnnouncementSchema(everyone)(t)
      .safeParse({ ...EMPTY_ANNOUNCEMENT, ...values })
      .error?.issues.map(({ path }) => path.join('.')) ?? [];

  it.each([
    [{}, ['title_en']],
    [{ title_en: 'T' }, ['body_en']],
    [{ body_en: 'B' }, ['title_en']],
    [{ title_ar: 'ع' }, ['body_ar']],
    [{ body_ar: 'ن' }, ['title_ar']],
    [{ title_en: 'T', body_en: 'B', title_ar: 'ع' }, ['body_ar']],
    [{ title_ar: 'ع', body_ar: 'ن' }, []],
  ])('with %j is %j', (values, expected) => {
    expect(missing(values)).toEqual(expected);
  });

  it('is a department, from whoever may not tell everybody', () => {
    const text = { title_en: 'T', body_en: 'B' };
    expect(missing(text, false)).toEqual(['department_id']);
    expect(missing({ ...text, department_id: 'd-eng' }, false)).toEqual([]);
  });
});
