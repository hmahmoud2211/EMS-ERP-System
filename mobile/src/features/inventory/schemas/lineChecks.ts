import type { TFunction } from 'i18next';

import { compareDecimals, normalDecimal } from '@/components';
import { isPositiveDecimal } from '@/validation/decimals';

import type { Tracking } from '../api/catalogueApi';
import { QUANTITY } from '../constants/stock';
import { serialsIn } from '../utils/serials';

// As a label's barcode holds one.
const LABEL = /^[\x20-\x7E]{1,100}$/;

interface CheckedLine {
  way: 'in' | 'out';
  product: { tracking: Tracking; unit: { decimal_places: number } } | null;
  quantity: string;
  free: string | null;
  lot_number: string;
  serial_numbers: string;
}
type Wrong = (field: string, message: string) => void;

/** The lot or the serial numbers that a line names: as many as it may have, each once. */
export function checkLabels(t: TFunction, line: CheckedLine, most: number, wrong: Wrong): void {
  const { product, lot_number: lot, serial_numbers: text } = line;
  if (product?.tracking === 'lot' && !LABEL.test(lot)) {
    wrong('lot_number', lot === '' ? t('validation.required') : t('inventory.lines.labelProblem'));
  }
  if (product?.tracking !== 'serial') return;
  const numbers = serialsIn(text);
  const field = 'serial_numbers';
  if (numbers.length === 0) wrong(field, t('validation.required'));
  else if (numbers.length > most) wrong(field, t('inventory.lines.manySerials', { max: most }));
  else if (new Set(numbers).size < numbers.length) wrong(field, t('inventory.lines.sameSerial'));
  else if (!numbers.every((number) => LABEL.test(number))) {
    wrong(field, t('inventory.lines.labelProblem'));
  }
}

/** A quantity as fine as the product's unit, and no more than there is to take. */
export function checkQuantity(t: TFunction, line: CheckedLine, wrong: Wrong): void {
  const { product, quantity, free, way } = line;
  const decimals = product?.unit.decimal_places ?? QUANTITY.decimals;
  // A pattern can't ask for none to nought decimals.
  const fine = isPositiveDecimal(quantity, { ...QUANTITY, decimals: Math.max(decimals, 1) });
  if (!fine || (decimals === 0 && normalDecimal(quantity).includes('.'))) {
    wrong(
      'quantity',
      decimals === 0
        ? t('inventory.lines.wholeProblem')
        : t('inventory.lines.quantityProblem', { decimals }),
    );
  } else if (way === 'out' && free && compareDecimals(normalDecimal(quantity), free) === 1) {
    wrong('quantity', t('inventory.lines.onlyFree', { quantity: free }));
  }
}
