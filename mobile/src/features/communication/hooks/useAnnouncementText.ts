import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { useFormatters, useLocalizedName } from '@/localization';

import type { AnnouncementItem } from '../api/announcementsApi';

/** The words for an announcement: what it is called, whom it is for, and since when. */
export function useAnnouncementText() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  return useMemo(
    () => ({
      title: (item: Pick<AnnouncementItem, 'title_en' | 'title_ar'>) =>
        name(item.title_en, item.title_ar),
      audience: ({ department }: Pick<AnnouncementItem, 'department'>) =>
        department
          ? name(department.name_en, department.name_ar)
          : t('communication.audience.everyone'),
      /** When it was published, or that it isn't yet. */
      when: ({ published_at: at }: Pick<AnnouncementItem, 'published_at'>) =>
        at === null ? t('communication.unpublished') : format.date(at),
    }),
    [t, format, name],
  );
}
