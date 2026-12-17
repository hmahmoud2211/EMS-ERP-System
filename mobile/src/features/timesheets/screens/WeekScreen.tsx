import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionBar,
  AppButton,
  ChoiceSheet,
  PeriodSwitcher,
  QueryState,
  ScreenContainer,
} from '@/components';
import { SentRecordOutcome } from '@/features/approvals';

import { WeekDays } from '../components/WeekDays';
import { WeekNotices } from '../components/WeekNotices';
import { WeekSummary } from '../components/WeekSummary';
import { useWeekScreen } from '../hooks/useWeekScreen';

/** One's own week: what its days went into, and sending it for approval. */
export function WeekScreen() {
  const { t } = useTranslation();
  const title = t('timesheets.week.mine');
  const { allowed, query, week, period, minutes, actions, ...days } = useWeekScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  const { send, types, outcome } = actions;
  return (
    <ScreenContainer
      scroll
      title={title}
      footer={
        send && (
          <ActionBar>
            <AppButton
              label={t('approvals.records.send')}
              onPress={send.onPress}
              loading={send.sending}
            />
          </ActionBar>
        )
      }
    >
      {period && (
        <PeriodSwitcher
          {...period}
          previousLabel={t('timesheets.week.previous')}
          nextLabel={t('timesheets.week.next')}
        />
      )}
      {week ? (
        <>
          <WeekNotices week={week} />
          <WeekSummary minutes={minutes} status={week.sheet?.status} number={week.sheet?.number} />
          <WeekDays {...days} />
          <SentRecordOutcome {...outcome} />
        </>
      ) : (
        <QueryState query={query} />
      )}
      <ChoiceSheet {...types} />
    </ScreenContainer>
  );
}
