import { useTranslation } from 'react-i18next';

import type { AppIconName } from '@/components';
import { useSessionSummary } from '@/hooks/useSessionSummary';
import { type TranslationKey, useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import type { CountedResource } from '../api/homeApi';
import { useActiveCountQuery } from './useActiveCountQuery';

interface Stat {
  resource: CountedResource;
  permission: string;
  labelKey: TranslationKey;
  icon: AppIconName;
}

/** The counts Home offers to whoever may see each list (PERMISSIONS §5). */
export const ORGANIZATION_STATS: readonly Stat[] = [
  {
    resource: 'users',
    permission: 'users.view',
    labelKey: 'home.stats.users',
    icon: 'account-group-outline',
  },
  {
    resource: 'departments',
    permission: 'organizations.view',
    labelKey: 'home.stats.departments',
    icon: 'sitemap-outline',
  },
  {
    resource: 'employees',
    permission: 'employees.view',
    labelKey: 'home.stats.employees',
    icon: 'badge-account-outline',
  },
];

/** The active organization's size, one figure per list the user may see. */
export function useOrganizationWidget() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { can } = usePermissions();
  const organization = useSessionSummary()?.organizationName ?? null;
  const queries = [
    useActiveCountQuery('users', can('users.view')),
    useActiveCountQuery('departments', can('organizations.view')),
    useActiveCountQuery('employees', can('employees.view')),
  ];
  const shown = ORGANIZATION_STATS.map((stat, index) => ({ stat, query: queries[index]! })).filter(
    ({ stat }) => can(stat.permission),
  );
  const failed = shown.filter(({ query }) => query.isError);
  return {
    title: organization ?? t('home.widgets.organization'),
    stats: shown.map(({ stat, query }) => ({
      key: stat.resource,
      label: t(stat.labelKey),
      icon: stat.icon,
      value: typeof query.data === 'number' ? format.number(query.data) : t('dashboard.noValue'),
    })),
    loading: shown.some(({ query }) => query.isPending),
    error: failed[0]?.query.error ?? null,
    retry: () => failed.forEach(({ query }) => void query.refetch()),
  };
}
