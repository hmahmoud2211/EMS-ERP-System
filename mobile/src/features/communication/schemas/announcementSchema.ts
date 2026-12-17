import type { TFunction } from 'i18next';
import { z } from 'zod';

import { optionalText, requireOneName } from '@/validation/fields';
import { uploadedFiles } from '@/validation/uploads';

const MAX_TITLE = 200;
const MAX_BODY = 10_000;

/** A title and a text belong together, in each language. */
const PAIRS = [
  ['title_en', 'body_en'],
  ['title_ar', 'body_ar'],
] as const;

/**
 * `AnnouncementCreate` and `AnnouncementUpdate` (D-111): in English, Arabic, or both. `everyone`
 * says whether the user may tell the whole organization; otherwise a department is needed.
 */
export const createAnnouncementSchema = (everyone: boolean) => (t: TFunction) =>
  z
    .object({
      title_en: optionalText(t, MAX_TITLE),
      body_en: optionalText(t, MAX_BODY),
      title_ar: optionalText(t, MAX_TITLE),
      body_ar: optionalText(t, MAX_BODY),
      department_id: z
        .string()
        .nullable()
        .refine((id) => everyone || Boolean(id), t('validation.required')),
      expires_on: z.string().nullable(),
      files: uploadedFiles(t),
    })
    .superRefine((values, context) => {
      const message = t('validation.required');
      const missing = (path: string) => context.addIssue({ code: 'custom', path: [path], message });
      for (const [title, body] of PAIRS) {
        if (values[title] === '' && values[body] !== '') missing(title);
        if (values[body] === '' && values[title] !== '') missing(body);
      }
      // With a text and no title, that is what is missing.
      if (values.body_en === '' && values.body_ar === '') {
        requireOneName(t, 'title_en', 'title_ar')(values, context);
      }
    });
export type AnnouncementValues = z.infer<ReturnType<ReturnType<typeof createAnnouncementSchema>>>;
