import { useTimeZone } from '@/localization';
import { wallTimeOf } from '@/utils/zonedTime';

/** Today's calendar date (`YYYY-MM-DD`) on the user's clock, which needn't be the device's. */
export function useToday(): string {
  return wallTimeOf(new Date(), useTimeZone()).date;
}
