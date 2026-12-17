import type { ReactElement } from 'react';

import type { DataListQuery } from '@/api';
import { DataList, ListItem, type ListItemProps } from '@/components';

import { useScheduleAssignmentList, useShiftAssignmentList } from '../hooks/useAssignmentLists';
import type { useAssignmentsScreen } from '../hooks/useAssignmentsScreen';

export interface AssignmentListProps {
  screen: ReturnType<typeof useAssignmentsScreen>;
  header: ReactElement;
}

interface AssignmentRowsProps<Item> extends AssignmentListProps {
  list: {
    query: DataListQuery<Item>;
    row: (item: Item) => ListItemProps;
    empty: { title: string; message: string };
  };
}

function AssignmentRows<Item extends { id: string }>({
  list,
  screen,
  header,
}: AssignmentRowsProps<Item>) {
  return (
    <DataList
      query={list.query}
      header={header}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <ListItem {...list.row(item)} person />}
      empty={{ ...list.empty, icon: 'calendar-account-outline' }}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      twoLine
    />
  );
}

/** Who works which schedule. */
export function ScheduleAssignmentList(props: AssignmentListProps) {
  const { filters, allowed, manages } = props.screen;
  return <AssignmentRows {...props} list={useScheduleAssignmentList(filters, allowed, manages)} />;
}

/** Who has another shift than their schedule's, or days off, for some days. */
export function ShiftAssignmentList(props: AssignmentListProps) {
  const { filters, allowed, manages } = props.screen;
  return <AssignmentRows {...props} list={useShiftAssignmentList(filters, allowed, manages)} />;
}
