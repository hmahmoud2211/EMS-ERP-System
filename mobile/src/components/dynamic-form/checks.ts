import type { TFunction } from 'i18next';

import { isUploadList, uploadProblem } from '@/utils/uploads';

import { compareDecimals, normalDecimal } from './decimals';
import type { DynamicField } from './definition';
import type { MoneyValue, RangeValue } from './state';

/**
 * Each type's own checks, as the server makes them (`field_values.py`), so most mistakes show
 * before sending. The server still checks everything, such as a currency's minor units and
 * whether a chosen person is active.
 */
export interface FieldProblem {
  /** The part of a compound value at fault, as the API names it: `amount`, `end`. */
  part?: 'amount' | 'currency' | 'start' | 'end';
  message: string;
}

const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
const PHONE = /^\+?[0-9 ()-]{5,30}$/;
const DECIMAL = /^-?\d+(?:\.(\d+))?$/;

/** The message for a required field left empty. */
export function requiredMessage(field: DynamicField, t: TFunction): string {
  const box = field.type === 'checkbox' || field.type === 'switch';
  return t(box ? 'validation.mustCheck' : 'validation.required');
}

/** Where a required compound value's error goes: on its first part. */
export function requiredPart(field: DynamicField): FieldProblem['part'] {
  return field.type === 'currency' ? 'amount' : field.type === 'date_range' ? 'start' : undefined;
}

export function checkValue(field: DynamicField, value: unknown, t: TFunction): FieldProblem | null {
  const text = typeof value === 'string' ? value.trim() : '';
  switch (field.type) {
    case 'text': {
      const max = field.max_length ?? 200;
      return text.length > max ? { message: t('validation.tooLong', { max }) } : null;
    }
    case 'email':
      return EMAIL.test(text) ? null : { message: t('validation.email') };
    case 'phone':
      return PHONE.test(text) ? null : { message: t('validation.phone') };
    case 'number':
      return checkDecimal(normalDecimal(text), t, field.decimals ?? 0, field.min, field.max);
    case 'currency':
      return checkMoney(field, value as MoneyValue, t);
    case 'date_range': {
      const range = value as RangeValue;
      if (!range.start || !range.end) {
        return { part: range.start ? 'end' : 'start', message: t('validation.required') };
      }
      return range.end < range.start ? { part: 'end', message: t('validation.dateOrder') } : null;
    }
    case 'multi_select': {
      const max = field.max_items;
      const chosen = Array.isArray(value) ? value.length : 0;
      return max && chosen > max ? { message: t('validation.tooManyChoices', { max }) } : null;
    }
    case 'file':
      return checkFiles(value, field.max_files ?? 1, t);
    default:
      return null;
  }
}

function checkFiles(value: unknown, max: number, t: TFunction): FieldProblem | null {
  if (!isUploadList(value)) return null;
  if (value.length > max) return { message: t('validation.tooManyFiles', { max }) };
  const problem = uploadProblem(value);
  if (problem === null) return null;
  return { message: t(`validation.${problem === 'failed' ? 'uploadFailed' : 'uploading'}`) };
}

function checkMoney(field: DynamicField, money: MoneyValue, t: TFunction): FieldProblem | null {
  if (!(field.currencies ?? []).includes(money.currency)) {
    return { part: 'currency', message: t('validation.choose') };
  }
  // Never negative; the currency's own decimals are the server's to check.
  const low = field.min && (compareDecimals(field.min, '0') ?? 0) > 0 ? field.min : '0';
  const problem = checkDecimal(normalDecimal(money.amount), t, null, low, field.max);
  return problem && { ...problem, part: 'amount' };
}

function checkDecimal(
  text: string,
  t: TFunction,
  decimals: number | null,
  min: string | null | undefined,
  max: string | null | undefined,
): FieldProblem | null {
  const match = DECIMAL.exec(text);
  if (!match) return { message: t('validation.number') };
  if (decimals !== null && (match[1]?.length ?? 0) > decimals) {
    return { message: t('validation.decimals', { decimals }) };
  }
  if (min != null && (compareDecimals(text, min) ?? 0) < 0) {
    return { message: t('validation.atLeast', { min }) };
  }
  if (max != null && (compareDecimals(text, max) ?? 0) > 0) {
    return { message: t('validation.atMost', { max }) };
  }
  return null;
}
