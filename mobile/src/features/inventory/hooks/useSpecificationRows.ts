import { useState } from 'react';
import { type Control, useFieldArray, useFormState, useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { useLocalizedName } from '@/localization';

import { MAX_SPECIFICATIONS } from '../constants/products';
import type { ProductValues } from '../schemas/productSchema';
import { EMPTY_SPECIFICATION, toSpecificationBody } from '../utils/productValues';
import { useSpecificationText } from './useSpecificationText';

/** A product's specifications in its form: one open at a time, the others as rows. */
export function useSpecificationRows(control: Control<ProductValues>) {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const text = useSpecificationText();
  const { fields, append, remove } = useFieldArray({ control, name: 'specifications' });
  const values = useWatch({ control, name: 'specifications' });
  const { errors } = useFormState({ control, name: 'specifications' });
  const [opened, setOpened] = useState<number | null>(null);
  return {
    rows: fields.map((field, index) => {
      const row = values[index] ?? field;
      const invalid = errors.specifications?.[index] !== undefined;
      return {
        key: field.id,
        index,
        kind: row.kind,
        opened: index === opened,
        title:
          row.label_en || row.label_ar
            ? name(row.label_en || null, row.label_ar || null)
            : t('inventory.specifications.unnamed'),
        value: text(toSpecificationBody(row)),
        problem: invalid ? t('inventory.specifications.incomplete') : null,
        open: () => setOpened(index),
        remove: () => {
          setOpened(null);
          remove(index);
        },
      };
    }),
    close: () => setOpened(null),
    add:
      fields.length < MAX_SPECIFICATIONS
        ? () => {
            setOpened(fields.length);
            append(EMPTY_SPECIFICATION, { shouldFocus: false });
          }
        : null,
  };
}
export type SpecificationRow = ReturnType<typeof useSpecificationRows>['rows'][number];
