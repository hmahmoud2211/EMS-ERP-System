import { I18nManager } from 'react-native';

import { joinDetails } from '@/localization';

const isolated = (...parts: string[]) => parts.map((part) => `\u2068${part}\u2069`).join(' · ');

describe('joinDetails', () => {
  afterEach(() => jest.restoreAllMocks());

  it('leaves out what is empty, and adds nothing to plain left-to-right text', () => {
    expect(joinDetails(['SYN-1010', null, 'Bank', '', false, undefined])).toBe('SYN-1010 · Bank');
    expect(joinDetails([null, 'Bank'])).toBe('Bank');
    expect(joinDetails([])).toBe('');
  });

  it('keeps each part whole beside an Arabic one, and the line left to right', () => {
    expect(joinDetails(['Version 1', 'أحمد', '15 Dec 2026'])).toBe(
      `\u200E${isolated('Version 1', 'أحمد', '15 Dec 2026')}`,
    );
  });

  it('runs right to left in the Arabic app, whatever the first part is', () => {
    jest.replaceProperty(I18nManager, 'isRTL', true);
    // As Intl writes the day in Arabic, with marks between the numbers.
    const day = '15\u200F/12\u200F/2026';
    expect(joinDetails(['SYN-GEN-2026-00001', day])).toBe(
      `\u200F${isolated('SYN-GEN-2026-00001', day)}`,
    );
    expect(joinDetails([null, day])).toBe(day);
  });
});
