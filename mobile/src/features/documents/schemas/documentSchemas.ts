import type { TFunction } from 'i18next';
import { z } from 'zod';

import {
  codeField,
  optionalText,
  requiredText,
  requireOneName,
  wholeNumber,
} from '@/validation/fields';
import { uploadedFiles } from '@/validation/uploads';

import { splitTags } from '../utils/documentValues';

const MAX_TAGS = 20;
const MAX_TAG = 50;

const level = z.enum(['internal', 'confidential', 'restricted']);

/** `DocumentCreate` and `DocumentUpdate`; only a new document takes its file here. */
export function createDocumentSchema(t: TFunction) {
  return z
    .object({
      is_new: z.boolean(),
      file_id: uploadedFiles(t),
      title: requiredText(t, 200),
      description: optionalText(t, 2000),
      folder_id: z.string().nullable(),
      category_id: z.string().nullable(),
      confidentiality: level,
      tags: z
        .string()
        .refine((text) => splitTags(text).length <= MAX_TAGS, t('documents.tagsMany'))
        .refine(
          (text) => splitTags(text).every((tag) => tag.length <= MAX_TAG),
          t('documents.tagLong', { max: MAX_TAG }),
        ),
      expires_on: z.string().nullable(),
      remind_days_before: wholeNumber(t, 0, 365),
      owner_user_id: z.string().nullable(),
    })
    .superRefine((values, context) => {
      if (values.is_new && values.file_id.length === 0) {
        context.addIssue({ code: 'custom', path: ['file_id'], message: t('validation.required') });
      }
    });
}
export type DocumentValues = z.infer<ReturnType<typeof createDocumentSchema>>;

/** `VersionCreate`. */
export function createVersionSchema(t: TFunction) {
  return z.object({
    file_id: uploadedFiles(t, { required: true }),
    change_note: optionalText(t, 500),
  });
}

/** `FolderCreate` and `FolderUpdate`. */
export function createFolderSchema(t: TFunction) {
  return z.object({
    name: requiredText(t, 120),
    parent_id: z.string().nullable(),
    confidentiality: level,
  });
}
export type FolderValues = z.infer<ReturnType<typeof createFolderSchema>>;

function catalogued(t: TFunction) {
  return {
    code: codeField(t),
    name_en: optionalText(t, 200),
    name_ar: optionalText(t, 200),
    active: z.boolean(),
  };
}

/** `CategoryCreate` and `CategoryUpdate`. */
export function createCategorySchema(t: TFunction) {
  return z
    .object({ ...catalogued(t), retention_policy_id: z.string().nullable() })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}
export type CategoryValues = z.infer<ReturnType<typeof createCategorySchema>>;

/** `RetentionPolicyCreate` and `RetentionPolicyUpdate`. */
export function createRetentionPolicySchema(t: TFunction) {
  return z
    .object({
      ...catalogued(t),
      retain_days: wholeNumber(t, 1, 36525),
      action: z.enum(['review', 'archive', 'delete']),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}
export type RetentionPolicyValues = z.infer<ReturnType<typeof createRetentionPolicySchema>>;

/** `DocumentLinkCreate`: a document of the library for a record (D-125). */
export function createLinkSchema(t: TFunction) {
  return z
    .object({ document_id: z.string().nullable() })
    .refine(({ document_id: id }) => id !== null, {
      path: ['document_id'],
      message: t('validation.required'),
    });
}
export type LinkValues = z.infer<ReturnType<typeof createLinkSchema>>;
