import { useMemo } from 'react';

import { usePreferencesStore } from '@/stores/preferencesStore';

import {
  type FormatContext,
  formatCalendarDate,
  formatClockTime,
  formatDate,
  formatDateTime,
  formatDecimal,
  formatFileSize,
  formatMoney,
  formatNumber,
} from './format';
import { useTimeZone } from './timeZone';
import { useLanguage } from './useLanguage';

/** The formatters bound to the user's language, digit style, and time zone. */
export function useFormatters() {
  const language = useLanguage();
  const digits = usePreferencesStore((state) => state.digits);
  const timeZone = useTimeZone();
  return useMemo(() => {
    const context: FormatContext = { language, digits, timeZone };
    return {
      context,
      number: (value: number, options?: Intl.NumberFormatOptions) =>
        formatNumber(value, context, options),
      decimal: (value: string) => formatDecimal(value, context),
      money: (amount: string, currency: string) => formatMoney(amount, currency, context),
      fileSize: (bytes: number) => formatFileSize(bytes, context),
      date: (value: string | Date, length?: 'short' | 'long') => formatDate(value, context, length),
      dateTime: (value: string | Date) => formatDateTime(value, context),
      calendarDate: (value: string, length?: 'short' | 'long') =>
        formatCalendarDate(value, context, length),
      clockTime: (value: string) => formatClockTime(value, context),
    };
  }, [language, digits, timeZone]);
}
