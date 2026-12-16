import { useTranslation } from 'react-i18next';

import { AppTabs, FilterBar, LifecycleBadge, ListItem, ListScreen } from '@/components';

import { REQUEST_KINDS, type RequestKind } from '../constants/requestKinds';
import { useRequestList } from '../hooks/useRequestList';

export interface RequestsListProps {
  kind: RequestKind;
}

/** Corrections or overtime: one's own, and everybody's for whoever may see them. */
export function RequestsList({ kind }: RequestsListProps) {
  const { t } = useTranslation();
  const { tabs, filter, row, ...list } = useRequestList(kind);
  return (
    <ListScreen
      {...list}
      title={t(`attendance.${kind}.title`)}
      searchLabel={t('attendance.requests.search')}
      header={
        <>
          {tabs.tabs.length > 1 && <AppTabs {...tabs} />}
          <FilterBar {...filter} />
        </>
      }
      keyExtractor={(item) => item.id}
      renderItem={(item) => {
        const { status, ...texts } = row(item);
        return <ListItem {...texts} trailing={<LifecycleBadge status={status} />} />;
      }}
      empty={{ title: t(`attendance.${kind}.empty`), icon: REQUEST_KINDS[kind].icon }}
      twoLine
    />
  );
}
