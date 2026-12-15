import { renderHook } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import { I18nProvider, useFormatters } from '@/localization';
import { deviceTimeZone } from '@/localization/languages';

const MIDNIGHT_UTC = '2026-03-01T00:00:00Z';

function inZone(timeZone: string | null) {
  return function Wrapper({ children }: { children: ReactNode }) {
    return (
      <I18nProvider language="en" timeZone={timeZone}>
        {children}
      </I18nProvider>
    );
  };
}

describe('dates in the account time zone (Rule §18, D-083)', () => {
  it("shows an instant in the account's time zone", async () => {
    const { result } = await renderHook(() => useFormatters(), { wrapper: inZone('Asia/Tokyo') });
    expect(result.current.context.timeZone).toBe('Asia/Tokyo');
    expect(result.current.dateTime(MIDNIGHT_UTC)).toBe('1 Mar 2026, 09:00');
  });

  it("uses the device's time zone until the account has one", async () => {
    const { result } = await renderHook(() => useFormatters(), { wrapper: inZone(null) });
    expect(result.current.context.timeZone).toBe(deviceTimeZone());
  });
});
