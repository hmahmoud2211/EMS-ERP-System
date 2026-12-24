import type { TFunction } from 'i18next';
import { useCallback } from 'react';
import { z } from 'zod';

import { normalDecimal } from '@/components';
import { isZeroDecimal } from '@/utils/decimals';
import { useApiForm } from '@/validation/useApiForm';

import type { CountLine } from '../api/stockControlApi';
import { checkQuantity } from '../schemas/lineChecks';
import { useSaveCounted } from './useSaveCounted';

/** How much is in one place, from nothing up, as fine as the product's unit. */
export function useCountForm(countId: string, line: CountLine, onSaved: () => void) {
  const saveCounted = useSaveCounted(countId);
  const { product } = line;
  const serial = product.tracking === 'serial';
  const schema = useCallback(
    (t: TFunction) =>
      z
        .object({ quantity: z.string().min(1, t('validation.required')) })
        .superRefine(({ quantity }, context) => {
          if (isZeroDecimal(normalDecimal(quantity))) return;
          const counted = { product, quantity, way: 'in', free: null } as const;
          checkQuantity(t, { ...counted, lot_number: '', serial_numbers: '' }, (path, message) =>
            context.addIssue({ code: 'custom', path: [path], message }),
          );
        }),
    [product],
  );
  const { form, formError, submitWith } = useApiForm({
    schema,
    defaultValues: { quantity: '' },
    apiFields: ['quantity'],
  });
  const save = submitWith(async ({ quantity }) => {
    await saveCounted(line, normalDecimal(quantity));
    onSaved();
  });
  return {
    control: form.control,
    formError,
    saving: form.formState.isSubmitting,
    save: () => void save(),
    serial,
  };
}
