import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useSchedulesScreen } from '../hooks/useSchedulesScreen';

/** The organization's work schedules: which shift is worked on which days. */
export function WorkSchedulesScreen() {
  const { t } = useTranslation();
  const { row, ...list } = useSchedulesScreen();
  return (
    <ListScreen
      {...list}
      title={t('attendance.schedules.title')}
      searchLabel={t('attendance.schedules.search')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <RecordRow {...row(item)} />}
      empty={{
        title: t('attendance.schedules.empty'),
        message: t('attendance.schedules.emptyMessage'),
        icon: 'calendar-clock-outline',
      }}
      twoLine
    />
  );
}
