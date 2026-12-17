import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionBar,
  AppButton,
  AppCard,
  EmptyState,
  HubSections,
  QueryState,
  ScreenContainer,
} from '@/components';

import { WeekNotices } from '../components/WeekNotices';
import { WeekSummary } from '../components/WeekSummary';
import { useTimesheetsScreen } from '../hooks/useTimesheetsScreen';

/** One's own week, and the way to everything else in the module. */
export function TimesheetsScreen() {
  const { t } = useTranslation();
  const title = t('modules.timesheets.title');
  const { allowed, employee, query, week, summary, open, add, sections } = useTimesheetsScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!employee && sections.length === 0) {
    return (
      <ScreenContainer title={title}>
        <EmptyState
          title={t('timesheets.noEmployee')}
          message={t('timesheets.noEmployeeMessage')}
          icon="clipboard-text-clock-outline"
        />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer
      scroll
      title={title}
      footer={
        employee &&
        week && (
          <ActionBar>
            <AppButton label={t('timesheets.week.open')} onPress={open} variant="secondary" />
            {add && <AppButton label={t('timesheets.entries.new')} icon="plus" onPress={add} />}
          </ActionBar>
        )
      }
    >
      {employee &&
        (week && summary ? (
          <>
            <WeekSummary {...summary} title={t('timesheets.week.current')} />
            <WeekNotices week={week} />
          </>
        ) : (
          <AppCard>
            <QueryState query={query} />
          </AppCard>
        ))}
      <HubSections sections={sections} />
    </ScreenContainer>
  );
}
