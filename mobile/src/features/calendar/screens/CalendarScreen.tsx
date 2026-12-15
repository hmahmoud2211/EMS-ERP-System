import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, ActionBar, AppButton, AppTabs, ScreenContainer } from '@/components';

import { AgendaList } from '../components/AgendaList';
import { MonthView } from '../components/MonthView';
import { useCalendarScreen } from '../hooks/useCalendarScreen';

/** The calendar: a month with its days, or what is coming up. */
export function CalendarScreen() {
  const { t } = useTranslation();
  const { allowed, tabs, month, create } = useCalendarScreen();
  const title = t('modules.calendar.title');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  return (
    <ScreenContainer
      title={title}
      footer={
        create && (
          <ActionBar>
            <AppButton label={t('calendar.new')} icon="plus" onPress={create} />
          </ActionBar>
        )
      }
    >
      <AppTabs {...tabs} />
      {tabs.value === 'month' ? <MonthView {...month} /> : <AgendaList />}
    </ScreenContainer>
  );
}
