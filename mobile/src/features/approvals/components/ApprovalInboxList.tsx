import { useTranslation } from 'react-i18next';

import { DataList, FilterBar } from '@/components';

import { useApprovalInbox } from '../hooks/useApprovalLists';
import { ApprovalLinks } from './ApprovalLinks';
import { TaskRow } from './TaskRow';

/** The decisions that wait for the user, with their delegations above them. */
export function ApprovalInboxList() {
  const { t } = useTranslation();
  const list = useApprovalInbox();
  return (
    <DataList
      query={list.query}
      sort={list.sort}
      header={
        <>
          <ApprovalLinks />
          <FilterBar {...list.filter} />
        </>
      }
      filtered={list.filtered}
      onClearFilters={list.clear}
      keyExtractor={(task) => task.id}
      renderItem={(task) => <TaskRow task={task} onPress={() => list.open(task.id)} />}
      empty={{
        title: t('approvals.emptyInbox'),
        message: t('approvals.emptyInboxMessage'),
        icon: 'check-all',
      }}
      twoLine
    />
  );
}
