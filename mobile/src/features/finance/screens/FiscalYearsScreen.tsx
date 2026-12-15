import { useTranslation } from 'react-i18next';

import { ListItem, ListScreen } from '@/components';

import { useFiscalYearsScreen } from '../hooks/useFiscalYearsScreen';

/** The organization's fiscal years; entries post only into an open period of one. */
export function FiscalYearsScreen() {
  const { t } = useTranslation();
  const { row, ...list } = useFiscalYearsScreen();
  return (
    <ListScreen
      {...list}
      title={t('finance.years.title')}
      keyExtractor={(year) => year.id}
      renderItem={(year) => <ListItem {...row(year)} />}
      empty={{
        title: t('finance.years.empty'),
        message: t('finance.years.emptyMessage'),
        icon: 'calendar-month-outline',
      }}
      twoLine
    />
  );
}
