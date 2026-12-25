import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import {
  isolateLtr,
  isolateRtl,
  joinDetails,
  useFormatters,
  useLanguage,
  useLocalizedName,
} from '@/localization';
import { plainDecimal } from '@/utils/decimals';

import type { UnitRead } from '../api/catalogueApi';
import type { StockPlace } from '../api/stockApi';

export interface Named {
  name_en: string | null;
  name_ar: string | null;
}
/** What a product is counted in, as a record names it. */
export type UnitName = Pick<UnitRead, 'code' | 'name_ar'>;

/** How stock reads in the interface language: a quantity in its unit, a bin in its warehouse, and
 * the lot or the serial number of what is there. */
export function useStockText() {
  const { t } = useTranslation();
  const language = useLanguage();
  const name = useLocalizedName();
  const format = useFormatters();
  return useMemo(() => {
    // A name in Arabic reads the same for any number; a code does in English. A sign stays before
    // its number.
    const unitName = (unit: UnitName) =>
      language === 'ar' ? (unit.name_ar ?? unit.code) : unit.code;
    const counted = (number: string, unit: UnitName) =>
      language === 'ar'
        ? isolateRtl(`${isolateLtr(number)} ${unitName(unit)}`)
        : `${number} ${unitName(unit)}`;
    const quantity = (amount: string, unit: UnitName) =>
      counted(format.decimal(plainDecimal(amount)), unit);
    const named = (record: Named) => name(record.name_en, record.name_ar);
    const label = (lot: string | null | undefined, serial: string | null | undefined) => {
      if (serial) return t('inventory.stock.serial', { number: serial });
      return lot ? t('inventory.stock.lot', { number: lot }) : null;
    };
    return {
      named,
      quantity,
      unit: unitName,
      /** How much more or less, with its sign. */
      difference: (amount: string, unit: UnitName) => {
        const number = format.decimal(plainDecimal(amount));
        return counted(amount.startsWith('-') ? number : `+${number}`, unit);
      },
      /** The bin's code, which is what stands on the shelf, in its warehouse. */
      place: (place: StockPlace) => joinDetails([named(place.warehouse), place.code]),
      label,
      day: (date: string) => format.calendarDate(date),
      money: (money: { amount: string; currency: string }) =>
        format.money(money.amount, money.currency),
    };
  }, [t, language, name, format]);
}
export type StockText = ReturnType<typeof useStockText>;
