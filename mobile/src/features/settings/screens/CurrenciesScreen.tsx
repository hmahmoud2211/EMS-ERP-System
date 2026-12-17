import { useTranslation } from 'react-i18next';

import { AppSwitch, AppText, ListScreen } from '@/components';

import { useCurrenciesScreen } from '../hooks/useCurrenciesScreen';

/** The currencies the deployment's organizations may use. */
export function CurrenciesScreen() {
  const { t } = useTranslation();
  const screen = useCurrenciesScreen();
  return (
    <ListScreen
      title={t('settings.currencies.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('settings.currencies.search')}
      header={
        <>
          <AppText tone="secondary">{t('settings.currencies.intro')}</AppText>
          <AppSwitch
            label={t('settings.currencies.onlyActive')}
            value={screen.onlyActive}
            onValueChange={screen.setOnlyActive}
          />
        </>
      }
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      keyExtractor={(currency) => currency.code}
      renderItem={(currency) => <AppSwitch {...screen.row(currency)} variant="row" />}
      empty={{ title: t('settings.currencies.empty'), icon: 'cash-multiple' }}
      twoLine
    />
  );
}
