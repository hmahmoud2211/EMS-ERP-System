import { router } from 'expo-router';
import type { TFunction } from 'i18next';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import { z } from 'zod';

import { type ActionItem, normalDecimal } from '@/components';
import { useCurrencyOptions } from '@/features/settings';
import { useRecordAction } from '@/hooks/useRecordAction';
import { useRecordForm } from '@/hooks/useRecordForm';
import { toCalendarDate } from '@/utils/calendarDate';

import { plainDecimal } from '@/utils/decimals';
import { type ExchangeRateRead, exchangeRatesApi } from '../api/structuresApi';
import { rateField } from '../schemas/decimalText';
import { exchangeRates, useFinanceSettingsQuery } from './useFinanceQueries';

const MANAGE = 'finance.exchange_rates.manage';

const schema = (t: TFunction) =>
  z.object({
    currency_code: z.string().min(1, t('validation.required')),
    rate_date: z
      .string()
      .nullable()
      .refine((date): boolean => date !== null, t('validation.required')),
    rate: rateField(t),
  });
type Values = z.infer<ReturnType<typeof schema>>;

const toValues = (rate: ExchangeRateRead): Values => ({
  currency_code: rate.currency_code,
  rate_date: rate.rate_date,
  rate: plainDecimal(rate.rate),
});
const toBody = (values: Values) => ({
  currency_code: values.currency_code,
  rate_date: values.rate_date ?? '',
  rate: normalDecimal(values.rate),
});
type Body = ReturnType<typeof toBody>;

// A rate keeps its currency and day: another day's is another rate.
const send = {
  create: (body: Body, headers?: Record<string, string>) => exchangeRatesApi.create(body, headers),
  update: (id: string, { rate, version }: Body & { version: number }) =>
    exchangeRatesApi.update(id, { rate, version }),
};

/** A currency's rate on a day, new or not, with deleting it. */
export function useExchangeRateFormScreen() {
  const { t } = useTranslation();
  const remove = useRecordAction(
    (id: string) => exchangeRatesApi.remove(id),
    [exchangeRates.keys.all],
  );
  const form = useRecordForm({
    param: 'exchangeRateId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: exchangeRates.useOne,
    send,
    refresh: [exchangeRates.keys.all],
    schema,
    empty: { currency_code: '', rate_date: toCalendarDate(new Date()), rate: '' },
    toValues,
    toBody,
    apiFields: ['currency_code', 'rate_date', 'rate'],
    titles: {
      create: 'finance.rates.new',
      update: 'finance.rates.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  const { control } = form.form;
  const { record } = form;
  const settings = useFinanceSettingsQuery(form.screen.allowed);
  const base = settings.data?.base_currency_code;
  const currency = useWatch({ control, name: 'currency_code' });
  const askToDelete = async (id: string) => {
    const worked = await remove.run({
      send: id,
      confirm: {
        title: t('finance.rates.deleteTitle'),
        message: t('finance.rates.deleteMessage'),
        confirmLabel: t('actions.delete'),
        destructive: true,
      },
      done: t('records.done.deleted'),
    });
    if (worked && router.canGoBack()) router.back();
  };
  const actions: ActionItem[] = record
    ? [
        {
          key: 'delete',
          label: t('actions.delete'),
          icon: 'delete-outline',
          destructive: true,
          onPress: () => void askToDelete(record.id),
        },
      ]
    : [];
  return {
    screen: { ...form.screen, actions },
    control,
    editing: form.editing,
    currencies: (useCurrencyOptions(form.screen.allowed) ?? []).filter(
      ({ value }) => value !== base,
    ),
    helper: currency && base ? t('finance.rates.helper', { currency, base }) : undefined,
  };
}
