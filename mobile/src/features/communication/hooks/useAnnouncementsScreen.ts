import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useStatusFilter } from '@/hooks/useStatusFilter';
import { useToday } from '@/hooks/useToday';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import type { AnnouncementItem, AnnouncementStatus } from '../api/announcementsApi';
import { standingOf } from '../utils/announcements';
import { announcements, managed, PUBLISH, VIEW } from './useAnnouncementQueries';
import { useAnnouncementText } from './useAnnouncementText';

const STATUSES: readonly AnnouncementStatus[] = ['draft', 'published', 'withdrawn'];

/** What the user is told, and for whoever writes announcements, theirs with where each stands. */
export function useAnnouncementsScreen() {
  const { t } = useTranslation();
  const text = useAnnouncementText();
  const today = useToday();
  const { can } = usePermissions();
  const [view, setView] = useState<'told' | 'managed'>('told');
  const search = useListSearch();
  const status = useStatusFilter(STATUSES);
  const allowed = can(VIEW);
  const writes = can(PUBLISH);
  const managing = view === 'managed';
  const told = announcements.useList(search.term, allowed && !managing);
  const written = managed.useList(search.term, writes && managing, status.filters);
  return {
    allowed,
    tabs: writes
      ? {
          tabs: (['told', 'managed'] as const).map((value) => ({
            value,
            label: t(`communication.views.${value}`),
          })),
          value: view,
          onChange: setView,
        }
      : null,
    statuses: managing ? status.filter : null,
    search,
    query: managing ? written : told,
    filtered: search.filtered || (managing && status.filtered),
    onClearFilters: () => {
      search.clear();
      status.clear();
    },
    row: (item: AnnouncementItem) => ({
      title: text.title(item),
      subtitle: joinDetails([text.when(item), text.audience(item)]),
      // Whoever only reads sees nothing but what is published.
      status: managing ? standingOf(item, today) : null,
      onPress: () =>
        router.push({ pathname: ROUTES.announcement, params: { announcementId: item.id } }),
    }),
    create: writes
      ? { label: t('communication.new'), onPress: () => router.push(ROUTES.newAnnouncement) }
      : null,
  };
}
