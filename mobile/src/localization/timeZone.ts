import { createContext, useContext } from 'react';

import { deviceTimeZone } from './languages';

/** The signed-in user's time zone, when their account has one (Rule §18). */
export const TimeZoneContext = createContext<string | null>(null);

/** Where dates are shown: the account's time zone, or the device's until it has one. */
export function useTimeZone(): string {
  return useContext(TimeZoneContext) ?? deviceTimeZone();
}
