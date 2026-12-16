import type { TFunction } from 'i18next';
import { z } from 'zod';

import { requiredChoice, requireOrder } from '@/validation/choices';
import { optionalText, wholeNumber } from '@/validation/fields';
import { uploadedFiles } from '@/validation/uploads';

function contractFields(t: TFunction) {
  return z.object({
    employment_type_id: requiredChoice(t),
    reference: optionalText(t, 50),
    starts_on: z.string().nullable(),
    ends_on: z.string().nullable(),
    ended_on: z.string().nullable(),
    probation_ends_on: z.string().nullable(),
    notice_days: wholeNumber(t, 0, 365, { optional: true }),
    remind_days_before: wholeNumber(t, 0, 365),
    file_ids: uploadedFiles(t),
  });
}
export type ContractValues = z.infer<ReturnType<typeof contractFields>>;

const inOrder = (t: TFunction) =>
  requireOrder<ContractValues>(t, 'starts_on', ['ends_on', 'ended_on', 'probation_ends_on']);

/** `ContractCreate` and `ContractUpdate`. */
export function createContractSchema(t: TFunction) {
  return contractFields(t)
    .extend({ starts_on: requiredChoice(t) })
    .superRefine(inOrder(t));
}

/** `FirstContract`, a new employee's: without a first day, it starts the day they join. */
export function createFirstContractSchema(t: TFunction) {
  return contractFields(t).superRefine(inOrder(t));
}
