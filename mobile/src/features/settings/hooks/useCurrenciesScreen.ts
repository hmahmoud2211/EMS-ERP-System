import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { wholeListQuery } from '@/api';
import { useListSearch } from '@/hooks/useListSearch';
import { useRecordAction } from '@/hooks/useRecordAction';
import { joinDetails, useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';
import { matchesTerm } from '@/utils/matchesTerm';

import { currenciesApi, type CurrencyRead } from '../api/currenciesApi';
import { settingsKeys, useCurrenciesQuery } from './useSettingsQueries';

/**
 * The currencies of ISO 4217, each switched on or off for every organization. The API returns all
 * of them at once, so they are searched on the device.
 */
export function useCurrenciesScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const allowed = can('settings.currencies.manage');
  const list = useCurrenciesQuery(allowed);
  const search = useListSearch();
  const [onlyActive, setOnlyActive] = useState(false);
  const { run, sending } = useRecordAction(
    ({ code, active }: { code: string; active: boolean }) => currenciesApi.activate(code, active),
    [settingsKeys.currencies],
  );

  const rows = (list.data ?? []).filter(
    (currency) =>
      (!onlyActive || currency.is_active) &&
      matchesTerm(search.term, [currency.code, currency.name_en, currency.name_ar]),
  );
  const change = (currency: CurrencyRead, active: boolean) => {
    const label = name(currency.name_en, currency.name_ar);
    void run({
      send: { code: currency.code, active },
      confirm: active
        ? undefined
        : {
            title: t('settings.currencies.switchOffTitle', { currency: label }),
            message: t('settings.currencies.switchOffMessage'),
            confirmLabel: t('settings.modules.switchOff'),
            destructive: true,
          },
      done: t(active ? 'settings.currencies.switchedOn' : 'settings.currencies.switchedOff', {
        currency: label,
      }),
    });
  };

  return {
    allowed,
    search,
    query: wholeListQuery(list, rows),
    onlyActive,
    setOnlyActive,
    filtered: search.filtered || onlyActive,
    clear: () => {
      search.clear();
      setOnlyActive(false);
    },
    row: (currency: CurrencyRead) => ({
      label: name(currency.name_en, currency.name_ar),
      description: joinDetails([
        currency.code,
        t('settings.currencies.digits', { digits: currency.minor_units }),
      ]),
      value: currency.is_active,
      disabled: sending,
      onValueChange: (active: boolean) => change(currency, active),
    }),
  };
}
