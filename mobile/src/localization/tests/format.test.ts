import {
  type FormatContext,
  formatDate,
  formatDateTime,
  formatDays,
  formatDuration,
  formatDecimal,
  formatFileSize,
  formatMoney,
  formatMonth,
  formatMonths,
  formatNumber,
  formatTime,
  formatWeekday,
  localizeDigits,
  NOT_AVAILABLE,
} from '@/localization';

const english: FormatContext = { language: 'en', digits: 'latn', timeZone: 'Africa/Cairo' };
const arabic: FormatContext = { language: 'ar', digits: 'latn', timeZone: 'Africa/Cairo' };
const arabicDigits: FormatContext = { ...arabic, digits: 'arab' };

describe('numbers', () => {
  it('formats with Western or Arabic-Indic digits and separators', () => {
    expect(formatNumber(1234567.5, english)).toBe('1,234,567.5');
    expect(formatNumber(1234567.5, arabic)).toBe('1,234,567.5');
    expect(formatNumber(1234567.5, arabicDigits)).toBe('١٬٢٣٤٬٥٦٧٫٥');
    expect(formatNumber(0.256, english, { style: 'percent' })).toBe('26%');
    expect(formatNumber(Number.NaN, english)).toBe(NOT_AVAILABLE);
  });

  it('maps digits both ways', () => {
    expect(localizeDigits('2026-12-15', 'arab')).toBe('٢٠٢٦-١٢-١٥');
    expect(localizeDigits('٢٠٢٦', 'latn')).toBe('2026');
  });
});

describe('file sizes', () => {
  it('use the largest unit that fits, with a decimal only for small numbers', () => {
    expect(formatFileSize(0, english)).toBe('0 B');
    expect(formatFileSize(999, english)).toBe('999 B');
    expect(formatFileSize(2_400_000, english)).toBe('2.4 MB');
    expect(formatFileSize(25_000_000, english)).toBe('25 MB');
  });
});

describe('decimal strings and money', () => {
  it('groups decimal strings without turning them into floats', () => {
    expect(formatDecimal('1234.50', english)).toBe('1,234.50');
    expect(formatDecimal('-1000000', english)).toBe('-1,000,000');
    expect(formatDecimal('0.10', english)).toBe('0.10');
    // Beyond a float's precision: every digit is kept.
    expect(formatDecimal('12345678901234567890.123456789', english)).toBe(
      '12,345,678,901,234,567,890.123456789',
    );
    expect(formatDecimal('1234.50', arabicDigits)).toBe('١٬٢٣٤٫٥٠');
  });

  it('shows a value that is not a decimal string unchanged', () => {
    expect(formatDecimal('n/a', english)).toBe('n/a');
    expect(formatDecimal('1e5', english)).toBe('1e5');
  });

  it('leaves out the zeros the API stores beyond the currency’s decimals, and nothing else', () => {
    expect(formatMoney('1500.5000', 'EGP', english)).toBe('EGP\u00A01,500.50');
    expect(formatMoney('1500.0000', 'JPY', english)).toBe('JPY\u00A01,500');
    expect(formatMoney('1500.1250', 'KWD', english)).toBe('KWD\u00A01,500.125');
    expect(formatMoney('0.1234', 'EGP', english)).toBe('EGP\u00A00.1234');
    expect(formatMoney('1500', 'EGP', english)).toBe('EGP\u00A01,500.00');
    expect(formatMoney('-1500.5', 'EGP', english)).toBe('EGP\u00A0-1,500.50');
    expect(formatMoney('1500', 'JPY', english)).toBe('JPY\u00A01,500');
    expect(formatMoney('n/a', 'not a code', english)).toBe('not a code\u00A0n/a');
  });

  it('puts the ISO code on the side the language uses', () => {
    expect(formatMoney('1234.50', 'EGP', english)).toBe('EGP\u00A01,234.50');
    expect(formatMoney('1234.50', 'EGP', arabic)).toBe('\u20671,234.50\u00A0EGP\u2069');
    expect(formatMoney('1234.50', 'SAR', arabicDigits)).toBe('\u2067١٬٢٣٤٫٥٠\u00A0SAR\u2069');
  });
});

describe('durations', () => {
  it('are hours and minutes, without the part there is none of', () => {
    const texts = [0, 45, 60, 465, 1500 * 60].map((minutes) => formatDuration(minutes, english));
    expect(texts).toEqual(['0 min', '45 min', '1 h', '7 h 45 min', '1,500 h']);
    expect(formatDuration(-30, english)).toBe('-30 min');
  });

  it('read from right to left in Arabic, in the chosen digits', () => {
    expect(formatDuration(465, arabic)).toBe('\u20677 س 45 د\u2069');
    expect(formatDuration(465, arabicDigits)).toBe('\u2067٧ س ٤٥ د\u2069');
  });
});

describe('dates', () => {
  // 22:30 UTC is 00:30 the next day in Cairo (UTC+2).
  const instant = '2026-12-15T22:30:00Z';

  it('shows the date in the user’s time zone', () => {
    expect(formatDate(instant, english)).toBe('16 Dec 2026');
    expect(formatDate(instant, { ...english, timeZone: 'UTC' })).toBe('15 Dec 2026');
    expect(formatDate(instant, english, 'long')).toBe('16 December 2026');
  });

  it('uses the Gregorian calendar and the chosen digits in Arabic', () => {
    expect(formatDate(instant, arabic, 'long')).toMatch(/^16 ديسمبر 2026$/);
    expect(formatDate(instant, arabicDigits, 'long')).toMatch(/^١٦ ديسمبر ٢٠٢٦$/);
  });

  it('includes the local time', () => {
    expect(formatDateTime(instant, english)).toMatch(/^16 Dec 2026, 00:30$/);
  });

  it('names months and weekdays, and shows a time alone', () => {
    expect(formatMonth('2026-12-01', { ...english, timeZone: 'Pacific/Honolulu' })).toBe(
      'December 2026',
    );
    expect(formatMonth('2026-12-01', arabicDigits)).toBe('ديسمبر ٢٠٢٦');
    expect([1, 5, 7].map((day) => formatWeekday(day, english))).toEqual([
      'Monday',
      'Friday',
      'Sunday',
    ]);
    expect(formatWeekday(7, english, 'short')).toBe('Sun');
    expect(formatWeekday(5, arabic)).toBe('الجمعة');
    expect(formatTime(instant, english)).toBe('00:30');
  });

  it('never invents a date', () => {
    expect(formatDate('not a date', english)).toBe(NOT_AVAILABLE);
  });
});

describe('days', () => {
  it('say only the decimals there are', () => {
    expect(formatDays('21.00', english)).toBe('21 days');
    expect(formatDays('1.00', english)).toBe('1 day');
    expect(formatDays('0.00', english)).toBe('0 days');
    expect(formatDays('1.50', english)).toBe('1.5 days');
    expect(formatDays('-0.25', english)).toBe('-0.25 days');
  });

  it('show a plus where asked', () => {
    expect(formatDays('1.75', english, { signed: true })).toBe('+1.75 days');
    expect(formatDays('-3.00', english, { signed: true })).toBe('-3 days');
  });

  it('count the way Arabic does', () => {
    const plain = (text: string) => text.replace(/[\u2066-\u2069]/g, '');
    const days = (value: string, options?: { signed: boolean }) =>
      plain(formatDays(value, arabic, options));
    expect(days('1.00')).toBe('يوم واحد');
    expect(days('2.00')).toBe('يومان');
    expect(days('3.00')).toBe('3 أيام');
    expect(days('10.00')).toBe('10 أيام');
    expect(days('11.00')).toBe('11 يومًا');
    expect(days('99.00')).toBe('99 يومًا');
    expect(days('100.00')).toBe('100 يوم');
    expect(days('103.00')).toBe('103 أيام');
    expect(days('0.00')).toBe('0 يوم');
    expect(days('4.50')).toBe('4.5 يوم');
    expect(days('1.00', { signed: true })).toBe('+1 يوم');
    expect(plain(formatDays('21.00', arabicDigits))).toBe('٢١ يومًا');
  });

  it('keep a sign before its number in Arabic', () => {
    expect(formatDays('-5.00', arabic)).toBe('\u2067\u2066-5\u2069 أيام\u2069');
  });
});

describe('months', () => {
  it('are counted in either language', () => {
    expect([0, 1, 2, 18].map((count) => formatMonths(count, english))).toEqual([
      '0 months',
      '1 month',
      '2 months',
      '18 months',
    ]);
    expect([1, 2].map((count) => formatMonths(count, arabic))).toEqual(['شهر واحد', 'شهران']);
    const unmarked = (count: number) => formatMonths(count, arabic).replace(/[\u2066-\u2069]/g, '');
    expect([6, 11, 24, 100, 103].map(unmarked)).toEqual([
      '6 أشهر',
      '11 شهرًا',
      '24 شهرًا',
      '100 شهر',
      '103 أشهر',
    ]);
  });
});
