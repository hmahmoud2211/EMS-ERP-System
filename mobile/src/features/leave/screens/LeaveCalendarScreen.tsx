import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, MonthList, ScreenContainer } from '@/components';

import { AwayRow } from '../components/AwayRow';
import { useLeaveCalendarScreen } from '../hooks/useLeaveCalendarScreen';

/** A month of who is away, and under it those of the chosen day. */
export function LeaveCalendarScreen() {
  const { t } = useTranslation();
  const title = t('leave.calendar.title');
  const { allowed, month, row } = useLeaveCalendarScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  return (
    <ScreenContainer title={title}>
      <MonthList
        {...month}
        keyExtractor={(entry) => entry.id}
        renderItem={(entry) => <AwayRow {...row(entry)} />}
        empty={{ title: t('leave.calendar.empty'), icon: 'beach' }}
      />
    </ScreenContainer>
  );
}
