import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useLeaveTypesScreen } from '../hooks/useLeaveTypesScreen';

/** The kinds of leave the organization gives. */
export function LeaveTypesScreen() {
  const { t } = useTranslation();
  const { row, ...list } = useLeaveTypesScreen();
  return (
    <ListScreen
      {...list}
      title={t('leave.types.title')}
      searchLabel={t('leave.types.search')}
      keyExtractor={(type) => type.id}
      renderItem={(type) => <RecordRow {...row(type)} />}
      empty={{
        title: t('leave.types.empty'),
        message: t('leave.types.emptyMessage'),
        icon: 'shape-outline',
      }}
      twoLine
    />
  );
}
