import { type Href, router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage } from '@/api';
import { ROUTES } from '@/config/routes';
import { usePendingApprovalsQuery } from '@/features/approvals';
import { useDayTitle } from '@/hooks/useDayTitle';
import { useSessionSummary } from '@/hooks/useSessionSummary';
import { useToday } from '@/hooks/useToday';
import { type TranslationKey, useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import { useActiveCountQuery } from './useActiveCountQuery';

interface Figure {
  key: string;
  labelKey: TranslationKey;
  /** The user may see what it counts; nothing is asked for otherwise. */
  shown: boolean;
  query: ReturnType<typeof useActiveCountQuery>;
  href: Href;
}

/** What the overview card says: the organization, the day, and the figures of the user's role, one
 * for each list that they may see (PERMISSIONS §5). */
export function useOverview() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { can, moduleOn } = usePermissions();
  const summary = useSessionSummary();
  const day = useDayTitle();
  const today = useToday();
  const decides = moduleOn('approvals') && can('approvals.tasks.act');
  const [people, structure, accounts] = [
    can('employees.view'),
    can('organizations.view'),
    can('users.view'),
  ];
  const figures: Figure[] = [
    {
      key: 'waiting',
      labelKey: 'home.overview.waiting',
      shown: decides,
      query: usePendingApprovalsQuery(decides),
      href: ROUTES.requests,
    },
    {
      key: 'employees',
      labelKey: 'home.stats.employees',
      shown: people,
      query: useActiveCountQuery('employees', people),
      href: ROUTES.employees,
    },
    {
      key: 'departments',
      labelKey: 'home.stats.departments',
      shown: structure,
      query: useActiveCountQuery('departments', structure),
      href: ROUTES.departments,
    },
    {
      key: 'users',
      labelKey: 'home.stats.users',
      shown: accounts,
      query: useActiveCountQuery('users', accounts),
      href: ROUTES.users,
    },
  ];
  const shown = figures.filter((figure) => figure.shown);
  const failed = shown.filter(({ query }) => query.isError && query.data === undefined);
  return {
    organization: summary?.organizationName ?? t('home.noOrganization'),
    date: day(today),
    tiles: shown.map(({ key, labelKey, query, href }) => {
      const label = t(labelKey);
      const { data, isError, fetchStatus } = query;
      const gone = isError || fetchStatus === 'paused' || data === null;
      const known = typeof data === 'number' ? format.number(data) : null;
      const value = known ?? (gone ? t('dashboard.noValue') : null);
      return {
        key,
        label,
        value,
        accessibilityLabel: value ? t('dashboard.statLabel', { label, value }) : label,
        onPress: () => router.push(href),
      };
    }),
    problem: failed[0] && {
      message: apiErrorMessage(failed[0].query.error, t),
      onRetry: () => failed.forEach(({ query }) => void query.refetch()),
    },
  };
}
