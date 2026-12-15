import type { TFunction } from 'i18next';
import { z } from 'zod';

import { phoneField } from '@/validation/fields';

/** The contact details a user changes themselves (PERMISSIONS §2): only the phone. */
export function createContactFormSchema(t: TFunction) {
  return z.object({ phone: phoneField(t) });
}

export type ContactFormValues = z.infer<ReturnType<typeof createContactFormSchema>>;
