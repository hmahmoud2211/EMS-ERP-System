import { useMemo } from 'react';

import { usePreferencesStore } from '@/stores/preferencesStore';

import {
  type FormatContext,
  formatDate,
  formatDateTime,
  formatDecimal,
  formatMoney,
  formatNumber,
} from './format';
import { deviceTimeZone } from './languages';
import { useLanguage } from './useLanguage';

/** The formatters bound to the user's language, digit style, and time zone. */
export function useFormatters() {
  const language = useLanguage();
  const digits = usePreferencesStore((state) => state.digits);
  return useMemo(() => {
    const context: FormatContext = { language, digits, timeZone: deviceTimeZone() };
    return {
      context,
      number: (value: number, options?: Intl.NumberFormatOptions) =>
        formatNumber(value, context, options),
      decimal: (value: string) => formatDecimal(value, context),
      money: (amount: string, currency: string) => formatMoney(amount, currency, context),
      date: (value: string | Date, length?: 'short' | 'long') => formatDate(value, context, length),
      dateTime: (value: string | Date) => formatDateTime(value, context),
    };
  }, [language, digits]);
}
