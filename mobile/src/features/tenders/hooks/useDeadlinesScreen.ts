import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import type { UpcomingDeadline } from '../api/tendersApi';
import { deadlines, VIEW } from './useTenderQueries';
import { useTenderText } from './useTenderText';

/** Every tender's deadlines from now on, the soonest first: what the sales team is held to. */
export function useDeadlinesScreen() {
  const { t } = useTranslation();
  const text = useTenderText();
  const { can } = usePermissions();
  const allowed = can(VIEW);
  // From the time the page opened: one that passes while it is open stays in view.
  const [from] = useState(() => new Date().toISOString());
  return {
    allowed,
    query: deadlines.useList('', allowed, {
      due_at__gte: from,
      status: ['open', 'submitted'],
    }),
    row: (deadline: UpcomingDeadline) => ({
      title: text.deadline(deadline),
      subtitle: joinDetails([deadline.tender.number, deadline.tender.title]),
      meta: text.time(deadline.due_at) ?? undefined,
      status: deadline.tender.status,
      onPress: () =>
        router.push({ pathname: ROUTES.tender, params: { tenderId: deadline.tender.id } }),
    }),
    empty: t('tenders.deadlines.none'),
  };
}
