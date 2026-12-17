import type { TFunction } from 'i18next';
import { z } from 'zod';

import { optionalText, requiredText } from '@/validation/fields';

/** `ActivityCreate` and `ActivityUpdate`, with the date and the time each a field of its own. */
export function createActivitySchema(t: TFunction) {
  return z
    .object({
      kind: z.enum(['call', 'meeting', 'visit', 'email', 'follow_up', 'note']),
      subject: requiredText(t, 200),
      /** Who it is with, unless the form was started from a record. */
      customer_id: z.string().nullable(),
      has_record: z.boolean(),
      /** Empty for nobody in particular. */
      contact_id: z.string(),
      date: z.string().nullable(),
      time: z.string().nullable(),
      done: z.boolean(),
      /** Minutes before, or empty for no reminder. */
      reminder: z.string(),
      owner_user_id: z.string().nullable(),
      notes: optionalText(t, 4000),
      result: optionalText(t, 4000),
    })
    .superRefine((values, context) => {
      const required = (path: string) =>
        context.addIssue({ code: 'custom', path: [path], message: t('validation.required') });
      if (!values.has_record && values.customer_id === null) required('customer_id');
      if (values.date === null) required('date');
      if (values.time === null) required('time');
    });
}
export type ActivityValues = z.infer<ReturnType<typeof createActivitySchema>>;
