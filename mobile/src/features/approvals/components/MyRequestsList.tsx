import { useTranslation } from 'react-i18next';

import { DataList, FilterBar } from '@/components';

import { useMyRequests } from '../hooks/useApprovalLists';
import { RequestRow } from './RequestRow';

/** The requests the user raised, the latest first. */
export function MyRequestsList() {
  const { t } = useTranslation();
  const list = useMyRequests();
  return (
    <DataList
      query={list.query}
      search={list.search}
      searchLabel={t('approvals.searchMine')}
      header={<FilterBar {...list.filter} />}
      filtered={list.filtered}
      onClearFilters={list.clear}
      keyExtractor={(request) => request.id}
      renderItem={(request) => (
        <RequestRow request={request} onPress={() => list.open(request.id)} />
      )}
      empty={{
        title: t('approvals.emptyMine'),
        message: t('approvals.emptyMineMessage'),
        icon: 'clipboard-text-outline',
      }}
      twoLine
    />
  );
}
