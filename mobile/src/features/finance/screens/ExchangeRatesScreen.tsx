import { useTranslation } from 'react-i18next';

import { FilterBar, ListItem, ListScreen } from '@/components';

import { useExchangeRatesScreen } from '../hooks/useExchangeRatesScreen';

/** The exchange rates that entries in other currencies are converted at. */
export function ExchangeRatesScreen() {
  const { t } = useTranslation();
  const { row, filter, ...list } = useExchangeRatesScreen();
  return (
    <ListScreen
      {...list}
      title={t('finance.rates.title')}
      header={<FilterBar {...filter} />}
      keyExtractor={(rate) => rate.id}
      renderItem={(rate) => <ListItem {...row(rate)} />}
      empty={{
        title: t('finance.rates.empty'),
        message: t('finance.rates.emptyMessage'),
        icon: 'swap-horizontal',
      }}
      twoLine
    />
  );
}
