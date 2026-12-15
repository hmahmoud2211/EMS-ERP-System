import type { TFunction } from 'i18next';
import { z } from 'zod';

// The API's phone format (`app.shared.schemas.fields.Phone`): digits, spaces, ( ) -, and a +.
const PHONE = /^\+?[0-9 ()-]{5,30}$/;

/** The contact details a user changes themselves (PERMISSIONS §2): only the phone. */
export function createContactFormSchema(t: TFunction) {
  return z.object({
    phone: z
      .string()
      .trim()
      .refine((value) => value === '' || PHONE.test(value), t('profile.phoneInvalid')),
  });
}

export type ContactFormValues = z.infer<ReturnType<typeof createContactFormSchema>>;
