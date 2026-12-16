import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, QueryState, ScreenContainer } from '@/components';

import { DayCard } from '../components/DayCard';
import { RequestDetail } from '../components/RequestDetail';
import { overtime } from '../hooks/useAttendanceQueries';
import { useRequestDetailScreen } from '../hooks/useRequestDetailScreen';

/** One overtime request, beside the day it is for, with what was worked beyond the plan. */
export function OvertimeRequestScreen() {
  const { t } = useTranslation();
  const { allowed, title, query, request, today } = useRequestDetailScreen(
    'overtime',
    overtime.useOne,
  );
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!request) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <RequestDetail kind="overtime" request={request}>
      {request.day && (
        <DayCard day={request.day} today={today} title={t('attendance.corrections.day')} />
      )}
    </RequestDetail>
  );
}
