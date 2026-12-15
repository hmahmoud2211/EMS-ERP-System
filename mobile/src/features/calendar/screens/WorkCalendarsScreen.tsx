import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useWorkCalendarsScreen } from '../hooks/useWorkCalendarsScreen';

/** The organization's working weeks: one for everyone, and others for branches that differ. */
export function WorkCalendarsScreen() {
  const { t } = useTranslation();
  const screen = useWorkCalendarsScreen();
  return (
    <ListScreen
      title={t('calendar.workCalendars.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('calendar.workCalendars.search')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <RecordRow {...screen.row(item)} />}
      empty={{
        title: t('calendar.workCalendars.empty'),
        message: t('calendar.workCalendars.emptyMessage'),
        icon: 'calendar-week-outline',
      }}
      create={screen.create}
      twoLine
    />
  );
}
