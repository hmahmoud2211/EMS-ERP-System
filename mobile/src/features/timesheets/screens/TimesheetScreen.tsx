import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  NoticeCard,
  QueryState,
  ReasonSheet,
  ScreenContainer,
} from '@/components';
import { SentRecordOutcome } from '@/features/approvals';

import { WeekDays } from '../components/WeekDays';
import { WeekSummary } from '../components/WeekSummary';
import { useTimesheetScreen } from '../hooks/useTimesheetScreen';

/** One timesheet: its days, who decides, and what may still be done with it. */
export function TimesheetScreen() {
  const { t } = useTranslation();
  const title = t('timesheets.list.one');
  const { allowed, query, sheet, summary, days, attended, outcome, reopening } =
    useTimesheetScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!sheet || !summary) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={sheet.number ?? title}>
      {sheet.reopen_reason && (
        <NoticeCard
          tone="warning"
          title={t('timesheets.notices.reopened')}
          message={sheet.reopen_reason}
        />
      )}
      <WeekSummary {...summary} days={days} />
      <WeekDays days={days} attended={attended} />
      <SentRecordOutcome {...outcome} />
      <ReasonSheet {...reopening} />
    </ScreenContainer>
  );
}
