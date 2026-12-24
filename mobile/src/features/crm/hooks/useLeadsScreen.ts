import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { useListSearch } from '@/hooks/useListSearch';
import { useListSort } from '@/hooks/useListSort';
import { usePermissions } from '@/permissions';

import type { LeadStatus } from '../api/crmApi';
import { CREATE, leads, VIEW } from './useCrmQueries';
import { useLeadRow } from './useLeadRow';
import { useMine } from './useMine';
import { useViewFilter } from '@/hooks/useViewFilter';

const STATUSES: readonly LeadStatus[] = ['new', 'contacted', 'qualified', 'disqualified'];

/** The leads that the user sees (D-122), the newest first. */
export function useLeadsScreen() {
  const { t } = useTranslation();
  const label = useLifecycleLabel();
  const { can } = usePermissions();
  const allowed = can(VIEW);
  const search = useListSearch();
  const mine = useMine();
  const view = useViewFilter(t('records.fields.status'), [
    ...STATUSES.map((status) => ({
      value: status,
      label: label(status),
      filters: { status },
    })),
    ...(mine ? [mine] : []),
  ]);
  const { sort, filters } = useListSort([
    { key: 'newest', label: 'sort.newest' },
    { key: 'changed', label: 'sort.latestChange', sort: '-updated_at' },
    { key: 'title', label: 'sort.recordTitle', sort: 'subject' },
  ]);
  return {
    allowed,
    search,
    filter: view.filter,
    filtered: search.filtered || view.filtered,
    clear: () => {
      search.clear();
      view.clear();
    },
    sort,
    query: leads.useList(search.term, allowed, { ...view.filters, ...filters }),
    row: useLeadRow(),
    create: can(CREATE)
      ? { label: t('crm.leads.new'), onPress: () => router.push(ROUTES.newLead) }
      : null,
  };
}
