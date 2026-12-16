import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ScreenContainer } from '@/components';
import { ROUTES } from '@/config/routes';

import { DayList } from '../components/DayList';
import { useDayList } from '../hooks/useDayList';

/** One's own days at work, and what is planned. Nobody needs a permission for it. */
export function OwnDaysScreen() {
  const { t } = useTranslation();
  const days = useDayList(null);
  return (
    <ScreenContainer title={t('attendance.days.mine')}>
      <DayList
        days={days}
        open={(date) => router.push({ pathname: ROUTES.ownAttendanceDay, params: { date } })}
      />
    </ScreenContainer>
  );
}
