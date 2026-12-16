import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useShiftsScreen } from '../hooks/useShiftScreens';

/** The organization's shifts: the hours that schedules are made of. */
export function ShiftsScreen() {
  const { t } = useTranslation();
  const { row, ...list } = useShiftsScreen();
  return (
    <ListScreen
      {...list}
      title={t('attendance.shifts.title')}
      searchLabel={t('attendance.shifts.search')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <RecordRow {...row(item)} />}
      empty={{
        title: t('attendance.shifts.empty'),
        message: t('attendance.shifts.emptyMessage'),
        icon: 'clock-outline',
      }}
      twoLine
    />
  );
}
