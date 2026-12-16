import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, QueryState, ScreenContainer } from '@/components';

import { DayCard } from '../components/DayCard';
import { RequestDetail } from '../components/RequestDetail';
import { StayCards } from '../components/StayCards';
import { corrections } from '../hooks/useAttendanceQueries';
import { useRequestDetailScreen } from '../hooks/useRequestDetailScreen';

/** One correction, beside the day as it is now and, once it took effect, as it was. */
export function CorrectionScreen() {
  const { t } = useTranslation();
  const { allowed, title, query, request, today } = useRequestDetailScreen(
    'corrections',
    corrections.useOne,
  );
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!request) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  const { day } = request;
  return (
    <RequestDetail kind="corrections" request={request}>
      {day && <DayCard day={day} today={today} title={t('attendance.corrections.day')} />}
      <StayCards title={t('attendance.stays.title')} stays={day?.attendance?.stays ?? []} />
      <StayCards title={t('attendance.corrections.before')} stays={request.replaced_stays} />
    </RequestDetail>
  );
}
