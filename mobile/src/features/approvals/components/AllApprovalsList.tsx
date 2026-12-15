import { useTranslation } from 'react-i18next';

import { DataList, FilterBar } from '@/components';

import { useAllApprovals } from '../hooks/useApprovalLists';
import { ApprovalRow } from './ApprovalRow';

/** Every approval the user oversees, the latest first. */
export function AllApprovalsList() {
  const { t } = useTranslation();
  const list = useAllApprovals();
  return (
    <DataList
      query={list.query}
      search={list.search}
      searchLabel={t('approvals.searchAll')}
      header={<FilterBar {...list.filter} />}
      filtered={list.filtered}
      onClearFilters={list.clear}
      keyExtractor={(approval) => approval.id}
      renderItem={(approval) => (
        <ApprovalRow approval={approval} onPress={() => list.open(approval.id)} />
      )}
      empty={{ title: t('approvals.emptyAll'), icon: 'clipboard-text-outline' }}
      twoLine
    />
  );
}
