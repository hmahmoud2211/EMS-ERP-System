import { useTranslation } from 'react-i18next';

import { AppText, DashboardRow, DashboardWidget } from '@/components';

import { useAwayWidget } from '../hooks/useAwayWidget';

/** On Home, for whoever may see the leave calendar: who is away today. Never what for. */
export function AwayWidget() {
  const { t } = useTranslation();
  const { query, people, more, open } = useAwayWidget();
  return (
    <DashboardWidget
      title={t('leave.widgets.away')}
      icon="calendar-remove-outline"
      onPress={open}
      query={query}
    >
      {people.length === 0 && <AppText tone="secondary">{t('leave.widgets.nobodyAway')}</AppText>}
      {people.map(({ key, ...row }) => (
        <DashboardRow key={key} {...row} />
      ))}
      {more && <AppText tone="secondary">{more}</AppText>}
    </DashboardWidget>
  );
}
