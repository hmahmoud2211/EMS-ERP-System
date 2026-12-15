import { useQuery } from '@tanstack/react-query';

import { resourceQueries } from '@/api';

import { entriesApi } from '../api/entriesApi';
import {
  accountRolesApi,
  accountsApi,
  exchangeRatesApi,
  financeSettingsApi,
  fiscalYearsApi,
  journalsApi,
} from '../api/structuresApi';

export const accounts = resourceQueries('accounts', accountsApi);
export const journals = resourceQueries('journals', journalsApi);
export const fiscalYears = resourceQueries('fiscal-years', fiscalYearsApi);
export const entries = resourceQueries('journal-entries', entriesApi);
export const exchangeRates = resourceQueries('exchange-rates', exchangeRatesApi);
export const accountRoleKeys = ['account-roles'] as const;
export const financeSettingsKeys = ['finance-settings'] as const;

export function useAccountRolesQuery(enabled: boolean) {
  return useQuery({
    queryKey: accountRoleKeys,
    queryFn: ({ signal }) => accountRolesApi.list(signal),
    enabled,
  });
}

/** The organization's base currency and dual-control amount (`finance.view`). */
export function useFinanceSettingsQuery(enabled: boolean) {
  return useQuery({
    queryKey: financeSettingsKeys,
    queryFn: ({ signal }) => financeSettingsApi.get(signal),
    enabled,
  });
}
