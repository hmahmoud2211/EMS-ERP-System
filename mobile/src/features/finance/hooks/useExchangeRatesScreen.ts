import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useCurrencyOptions } from '@/features/settings';
import { useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import type { ExchangeRateRead } from '../api/structuresApi';
import { plainDecimal } from '../schemas/decimalText';
import { exchangeRates, useFinanceSettingsQuery } from './useFinanceQueries';

/** What each currency was worth in the base currency, day by day, the latest first. */
export function useExchangeRatesScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { can } = usePermissions();
  const allowed = can('finance.view');
  const manages = can('finance.exchange_rates.manage');
  const base = useFinanceSettingsQuery(allowed).data?.base_currency_code;
  const [currency, setCurrency] = useState<string | null>(null);
  const currencies = useCurrencyOptions(allowed) ?? [];
  return {
    allowed,
    query: exchangeRates.useList('', allowed, { currency_code: currency }),
    filter: {
      label: t('finance.rates.currency'),
      options: currencies
        .filter(({ value }) => value !== base)
        .map(({ value, label }) => ({ value, label })),
      value: currency,
      onChange: setCurrency,
    },
    filtered: currency !== null,
    onClearFilters: () => setCurrency(null),
    row: (item: ExchangeRateRead) => ({
      title: t('finance.rates.worth', {
        currency: item.currency_code,
        rate: format.decimal(plainDecimal(item.rate)),
        base: base ?? '',
      }),
      subtitle: format.calendarDate(item.rate_date),
      onPress: manages
        ? () => router.push({ pathname: ROUTES.exchangeRate, params: { exchangeRateId: item.id } })
        : undefined,
    }),
    create: manages
      ? { label: t('finance.rates.new'), onPress: () => router.push(ROUTES.newExchangeRate) }
      : null,
  };
}
