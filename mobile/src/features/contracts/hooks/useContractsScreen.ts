import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { ListFilters } from '@/api';
import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useListSort } from '@/hooks/useListSort';
import { useSessionSummary } from '@/hooks/useSessionSummary';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import type { ContractListItem } from '../api/contractsApi';
import { contracts, CREATE, VIEW } from './useContractQueries';
import { useContractText } from './useContractText';

/** The contracts that the user sees (D-130): everybody's, or those of the people they cover. The
 * newest first. */
export function useContractsScreen() {
  const { t } = useTranslation();
  const text = useContractText();
  const { can, scopeOf } = usePermissions();
  const userId = useSessionSummary()?.userId ?? '';
  const allowed = can(VIEW);
  const search = useListSearch();
  const views: { value: string; label: string; filters: ListFilters }[] = [
    ...(scopeOf(VIEW) === 'own'
      ? []
      : [{ value: 'mine', label: t('contracts.list.mine'), filters: { owner_user_id: userId } }]),
    {
      value: 'preparing',
      label: t('contracts.list.preparing'),
      filters: { status: ['draft', 'returned'] },
    },
    { value: 'in_review', label: t('lifecycle.in_review'), filters: { status: 'in_review' } },
    {
      value: 'under_way',
      label: t('contracts.list.underWay'),
      filters: { status: ['approved', 'active'] },
    },
    { value: 'completed', label: t('lifecycle.completed'), filters: { status: 'completed' } },
    {
      value: 'closed',
      label: t('contracts.list.closed'),
      filters: { status: ['rejected', 'terminated'] },
    },
  ];
  const [chosen, setChosen] = useState<string | null>(null);
  const view = views.find(({ value }) => value === chosen);
  const { sort, filters } = useListSort([
    { key: 'newest', label: 'sort.newest' },
    { key: 'number', label: 'sort.number', sort: '-number' },
    { key: 'title', label: 'sort.recordTitle', sort: 'title' },
    { key: 'value', label: 'contracts.list.valueHigh', sort: '-value' },
  ]);
  return {
    allowed,
    search,
    filter: { label: t('contracts.list.show'), options: views, value: chosen, onChange: setChosen },
    filtered: search.filtered || view !== undefined,
    clear: () => {
      search.clear();
      setChosen(null);
    },
    sort,
    query: contracts.useList(search.term, allowed, { ...view?.filters, ...filters }),
    row: (contract: ContractListItem) => ({
      title: contract.title,
      subtitle: joinDetails([contract.number, text.customer(contract)]),
      meta: joinDetails([
        text.money(contract.value.amount, contract.value.currency),
        text.span(contract.starts_on, contract.ends_on),
      ]),
      status: contract.status,
      onPress: () =>
        router.push({ pathname: ROUTES.customerContract, params: { contractId: contract.id } }),
    }),
    create: can(CREATE)
      ? { label: t('contracts.new'), onPress: () => router.push(ROUTES.newCustomerContract) }
      : null,
  };
}
