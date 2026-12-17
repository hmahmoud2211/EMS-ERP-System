import type { TFunction } from 'i18next';
import { z } from 'zod';

import { optionalText } from '@/validation/fields';

/** `OpportunityMove`: `lostStages` are the stages that end one as lost, which takes a reason. */
export const createMoveSchema = (lostStages: readonly string[]) => (t: TFunction) =>
  z
    .object({
      stage_id: z.string().nullable(),
      lost_reason_id: z.string().nullable(),
      note: optionalText(t, 1000),
    })
    .superRefine(({ stage_id: stage, lost_reason_id: reason }, context) => {
      const required = (path: string) =>
        context.addIssue({ code: 'custom', path: [path], message: t('validation.required') });
      if (stage === null) required('stage_id');
      else if (lostStages.includes(stage) && reason === null) required('lost_reason_id');
    });
export type MoveValues = z.infer<ReturnType<ReturnType<typeof createMoveSchema>>>;
