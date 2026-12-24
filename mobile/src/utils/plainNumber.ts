import { toWesternDigits } from '@/localization';

/** An identity or account number as the API checks it: without the spaces and dashes people
 * group it with, and in Western digits. */
export function plainNumber(text: string): string {
  return toWesternDigits(text).replace(/[\s-]/g, '');
}
