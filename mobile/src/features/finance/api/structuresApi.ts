import { apiClient, resourceApi, type Schema } from '@/api';

export type AccountRead = Schema<'AccountRead'>;
export type AccountType = Schema<'AccountType'>;
export type AccountSubtype = Schema<'AccountSubtype'>;
export type AccountRole = Schema<'AccountRole'>;
export type AccountRoleRead = Schema<'AccountRoleRead'>;
export type JournalRead = Schema<'JournalRead'>;
export type FiscalYearRead = Schema<'FiscalYearRead'>;
export type AccountingPeriodRead = Schema<'AccountingPeriodRead'>;
export type ExchangeRateRead = Schema<'ExchangeRateRead'>;
export type FinanceSettingsRead = Schema<'FinanceSettingsRead'>;

/** What the ledger is built on (D-095). Used only through this feature's hooks (Rule §8). */
export const accountsApi = resourceApi<
  AccountRead,
  AccountRead,
  Schema<'AccountCreate'>,
  Schema<'AccountUpdate'>
>('/accounts', 'code');

export const journalsApi = resourceApi<
  JournalRead,
  JournalRead,
  Schema<'JournalCreate'>,
  Schema<'JournalUpdate'>
>('/journals', 'code');

/** The latest first, each with its periods. A year isn't edited: it is created or deleted. */
export const fiscalYearsApi = resourceApi<
  FiscalYearRead,
  FiscalYearRead,
  Schema<'FiscalYearCreate'>,
  never
>('/fiscal-years');

export const periodsApi = resourceApi<never, AccountingPeriodRead, never, never>(
  '/accounting-periods',
);

/** The latest first. */
export const exchangeRatesApi = resourceApi<
  ExchangeRateRead,
  ExchangeRateRead,
  Schema<'ExchangeRateCreate'>,
  Schema<'ExchangeRateUpdate'>
>('/exchange-rates');

const role = (code: string) => `/account-roles/${encodeURIComponent(code)}`;

/** Which account postings mean by a role, such as "receivable" (ACCOUNTING_RULES §2). */
export const accountRolesApi = {
  async list(signal?: AbortSignal): Promise<AccountRoleRead[]> {
    const { data } = await apiClient.get<AccountRoleRead[]>('/account-roles', { signal });
    return data;
  },
  /** An account for the role, or none. */
  async assign(code: string, accountId: string | null): Promise<void> {
    if (accountId === null) await apiClient.delete(role(code));
    else await apiClient.put(role(code), { account_id: accountId });
  },
};

export const financeSettingsApi = {
  async get(signal?: AbortSignal): Promise<FinanceSettingsRead> {
    const { data } = await apiClient.get<FinanceSettingsRead>('/finance-settings', { signal });
    return data;
  },
  /** The API asks for a recent sign-in first (step-up). */
  async replace(body: Schema<'FinanceSettingsUpdate'>): Promise<FinanceSettingsRead> {
    const { data } = await apiClient.put<FinanceSettingsRead>('/finance-settings', body);
    return data;
  },
};
