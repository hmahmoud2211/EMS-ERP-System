import { plainDecimal } from '@/utils/decimals';

import { isolateLtr, isolateRtl } from './bidi';
import type { DigitStyle, Language } from './languages';

/** What every formatter needs: the language, the digit style (Q-010), and the user's time zone. */
export interface FormatContext {
  language: Language;
  digits: DigitStyle;
  timeZone: string;
}

/** Shown where a value isn't available: never a false zero or an invented date (Rule §19). */
export const NOT_AVAILABLE = '—';

const ARABIC_INDIC = '٠١٢٣٤٥٦٧٨٩';
const DECIMAL_STRING = /^(-)?(\d+)(?:\.(\d+))?$/;
// The Gregorian calendar always: some Arabic locales default to Hijri (DESIGN_SYSTEM §7).
const DATE_LOCALES: Record<Language, string> = {
  en: 'en-GB-u-ca-gregory-nu-latn',
  ar: 'ar-EG-u-ca-gregory-nu-latn',
};

/** Western digits for Arabic-Indic ones, as typed on an Arabic keyboard. */
export function toWesternDigits(text: string): string {
  return text.replace(/[٠-٩]/g, (digit) => String(ARABIC_INDIC.indexOf(digit)));
}

/** Digits in the chosen style. Engines differ in Arabic digit support, so the app maps them. */
export function localizeDigits(text: string, digits: DigitStyle): string {
  const western = toWesternDigits(text);
  return digits === 'arab'
    ? western.replace(/[0-9]/g, (digit) => ARABIC_INDIC[Number(digit)] ?? digit)
    : western;
}

/** A Western-formatted numeral ("1,234.5") in the chosen style, with Arabic separators. */
function localizeNumeral(text: string, digits: DigitStyle): string {
  if (digits === 'latn') return text;
  return localizeDigits(text, 'arab').replace(/,/g, '٬').replace(/\./g, '٫');
}

export function formatNumber(
  value: number,
  context: FormatContext,
  options?: Intl.NumberFormatOptions,
): string {
  if (!Number.isFinite(value)) return NOT_AVAILABLE;
  return localizeNumeral(new Intl.NumberFormat('en-US', options).format(value), context.digits);
}

/**
 * A decimal string from the API ("1234.50"), grouped and localized as text: money is never
 * turned into a float (Rule §13). A value that isn't a decimal string is shown unchanged.
 */
export function formatDecimal(value: string, context: FormatContext): string {
  const match = DECIMAL_STRING.exec(value.trim());
  if (!match) return value;
  const [, sign = '', whole = '', fraction] = match;
  const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  const text = `${sign}${grouped}${fraction === undefined ? '' : `.${fraction}`}`;
  return localizeNumeral(text, context.digits);
}

const minorDigits = new Map<string, number>();

/** How many decimals the currency has: 2 for EGP, 3 for KWD, none for JPY. */
function currencyDigits(currency: string): number {
  let digits = minorDigits.get(currency);
  if (digits === undefined) {
    try {
      const options = { style: 'currency', currency } as const;
      digits = new Intl.NumberFormat('en-US', options).resolvedOptions().maximumFractionDigits ?? 2;
    } catch {
      digits = 2; // Not a currency code the engine knows.
    }
    minorDigits.set(currency, digits);
  }
  return digits;
}

/**
 * "1500.5000" and "1500.5" as "1500.50": at least the currency's own decimals, so that an amount
 * reads the same wherever it is shown. Only zeros are added or left out.
 */
function trimAmount(amount: string, currency: string): string {
  if (!DECIMAL_STRING.test(amount.trim())) return amount;
  const [whole = '', fraction = ''] = amount.trim().split('.');
  const least = currencyDigits(currency);
  let end = fraction.length;
  while (end > least && fraction[end - 1] === '0') end -= 1;
  const shown = fraction.slice(0, end).padEnd(least, '0');
  return shown ? `${whole}.${shown}` : whole;
}

// A line never breaks between an amount and its currency.
const NO_BREAK_SPACE = '\u00A0';

/**
 * The ISO code on the side the language puts it: "EGP 1,234.50"; in Arabic the amount is read
 * first, so the code shows on its left in a right-to-left isolate.
 */
export function formatMoney(amount: string, currency: string, context: FormatContext): string {
  const number = formatDecimal(trimAmount(amount, currency), context);
  return context.language === 'ar'
    ? isolateRtl(`${number}${NO_BREAK_SPACE}${currency}`)
    : `${currency}${NO_BREAK_SPACE}${number}`;
}

const SIZE_UNITS = ['B', 'KB', 'MB', 'GB'] as const;

/** A file's size, such as "2.4 MB", with the units people know from their devices. */
export function formatFileSize(bytes: number, context: FormatContext): string {
  const step = bytes < 1000 ? 0 : Math.min(3, Math.floor(Math.log10(bytes) / 3));
  const value = bytes / 1000 ** step;
  const number = formatNumber(value, context, { maximumFractionDigits: value < 10 ? 1 : 0 });
  return `${number} ${SIZE_UNITS[step]}`;
}

// Hours and minutes as people write them beside a number.
const DURATION_UNITS: Record<Language, { hours: string; minutes: string }> = {
  en: { hours: 'h', minutes: 'min' },
  ar: { hours: 'س', minutes: 'د' },
};

/** A length of time from whole minutes, such as "7 h 45 min": attendance and timesheets. */
export function formatDuration(minutes: number, context: FormatContext): string {
  const units = DURATION_UNITS[context.language];
  const whole = Math.round(Math.abs(minutes));
  const hours = Math.floor(whole / 60);
  const rest = whole % 60;
  const parts = [
    hours > 0 && `${formatNumber(hours, context)} ${units.hours}`,
    (rest > 0 || hours === 0) && `${formatNumber(rest, context)} ${units.minutes}`,
  ].filter(Boolean);
  const text = `${minutes < 0 ? '-' : ''}${parts.join(' ')}`;
  return context.language === 'ar' ? isolateRtl(text) : text;
}

/** The word for a number of days. Arabic has one for 2, for 3 to 10, and for 11 to 99. */
function dayUnit(amount: string, language: Language): string {
  const days = amount.replace('-', '');
  if (language === 'en') return days === '1' ? 'day' : 'days';
  const last = days.includes('.') ? 0 : Number(days) % 100;
  if (last >= 3 && last <= 10) return 'أيام';
  return last >= 11 ? 'يومًا' : 'يوم';
}

/**
 * A number of days as the API's decimal text, such as "1.50" as "1.5 days": leave and its
 * balances. `signed` shows a plus too, where it says what was added.
 */
export function formatDays(value: string, context: FormatContext, { signed = false } = {}): string {
  const amount = plainDecimal(value);
  if (context.language === 'ar' && !signed) {
    if (amount === '1') return 'يوم واحد';
    if (amount === '2') return 'يومان';
  }
  const number = `${signed && !amount.startsWith('-') ? '+' : ''}${formatDecimal(amount, context)}`;
  const unit = dayUnit(amount, context.language);
  // A sign stays before its number, also in a line that runs the other way.
  return context.language === 'ar'
    ? isolateRtl(`${isolateLtr(number)} ${unit}`)
    : `${number} ${unit}`;
}

function monthUnit(count: number, language: Language): string {
  if (language === 'en') return count === 1 ? 'month' : 'months';
  const last = count % 100;
  if (last >= 3 && last <= 10) return 'أشهر';
  return last >= 11 ? 'شهرًا' : 'شهر';
}

/** A whole number of months, such as "6 months" of service. */
export function formatMonths(count: number, context: FormatContext): string {
  if (context.language === 'ar') {
    if (count === 1) return 'شهر واحد';
    if (count === 2) return 'شهران';
  }
  const text = `${formatNumber(count, context)} ${monthUnit(count, context.language)}`;
  return context.language === 'ar' ? isolateRtl(text) : text;
}

function formatInstant(
  value: string | Date,
  context: FormatContext,
  options: Intl.DateTimeFormatOptions,
): string {
  const date = typeof value === 'string' ? new Date(value) : value;
  if (Number.isNaN(date.getTime())) return NOT_AVAILABLE;
  const formatter = new Intl.DateTimeFormat(DATE_LOCALES[context.language], {
    ...options,
    timeZone: context.timeZone,
  });
  return localizeDigits(formatter.format(date), context.digits);
}

/** A UTC timestamp as a date in the user's time zone: short in lists, long in details. */
export function formatDate(
  value: string | Date,
  context: FormatContext,
  length: 'short' | 'long' = 'short',
): string {
  return formatInstant(value, context, { dateStyle: length === 'long' ? 'long' : 'medium' });
}

/**
 * A calendar date (`YYYY-MM-DD`), such as a joining date: the same day wherever it is read, so it
 * is never shifted into the user's time zone.
 */
export function formatCalendarDate(
  value: string,
  context: FormatContext,
  length: 'short' | 'long' = 'short',
): string {
  const utc = { ...context, timeZone: 'UTC' };
  return formatInstant(`${value}T00:00:00Z`, utc, {
    dateStyle: length === 'long' ? 'long' : 'medium',
  });
}

/** A calendar date's month, such as "December 2026". */
export function formatMonth(value: string, context: FormatContext): string {
  const utc = { ...context, timeZone: 'UTC' };
  return formatInstant(`${value}T00:00:00Z`, utc, { month: 'long', year: 'numeric' });
}

/** A weekday by its ISO number, Monday 1 to Sunday 7: "Sunday", or "Sun" over a narrow column. */
export function formatWeekday(
  weekday: number,
  context: FormatContext,
  length: 'short' | 'long' = 'long',
): string {
  // 1 January 2024 was a Monday.
  const day = `2024-01-0${weekday}T00:00:00Z`;
  return formatInstant(day, { ...context, timeZone: 'UTC' }, { weekday: length });
}

/** The time of day of a UTC timestamp, in the user's time zone. */
export function formatTime(value: string | Date, context: FormatContext): string {
  return formatInstant(value, context, { timeStyle: 'short' });
}

/** A clock time (`HH:MM`), such as a meeting's start: the same wherever it is read. */
export function formatClockTime(value: string, context: FormatContext): string {
  const utc = { ...context, timeZone: 'UTC' };
  return formatInstant(`2000-01-01T${value}:00Z`, utc, { timeStyle: 'short' });
}

export function formatDateTime(value: string | Date, context: FormatContext): string {
  return formatInstant(value, context, { dateStyle: 'medium', timeStyle: 'short' });
}
