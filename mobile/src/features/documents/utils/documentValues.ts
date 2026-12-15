import { uploadedIds } from '@/utils/uploads';
import { orNull, toWholeNumber } from '@/validation/fields';

import type { DocumentRead } from '../api/documentsApi';
import type { DocumentValues } from '../schemas/documentSchemas';

/** Tags as typed, separated by commas in either script: trimmed, and without repeats. */
export function splitTags(text: string): string[] {
  const tags = text.split(/[,،]/).map((tag) => tag.trim().toLowerCase());
  return [...new Set(tags.filter(Boolean))];
}

export const EMPTY_DOCUMENT: DocumentValues = {
  is_new: true,
  file_id: [],
  title: '',
  description: '',
  folder_id: null,
  category_id: null,
  confidentiality: 'internal',
  tags: '',
  expires_on: null,
  remind_days_before: '30',
  owner_user_id: null,
};

export function toDocumentValues(document: DocumentRead): DocumentValues {
  return {
    is_new: false,
    file_id: [],
    title: document.title,
    description: document.description ?? '',
    folder_id: document.folder_id,
    category_id: document.category?.id ?? null,
    confidentiality: document.confidentiality,
    tags: document.tags.join(', '),
    expires_on: document.expires_on,
    remind_days_before: String(document.remind_days_before),
    owner_user_id: document.owner?.id ?? null,
  };
}

/** The form's fields for the API, with the file and the owner apart: a new document takes the
 * one, an existing one the other. */
export function toDocumentBody(values: DocumentValues) {
  return {
    file_id: uploadedIds(values.file_id)[0] ?? '',
    owner_user_id: values.owner_user_id,
    fields: {
      title: values.title,
      description: orNull(values.description),
      folder_id: values.folder_id,
      category_id: values.category_id,
      confidentiality: values.confidentiality,
      tags: splitTags(values.tags),
      expires_on: values.expires_on,
      remind_days_before: toWholeNumber(values.remind_days_before) ?? 0,
    },
  };
}
export type DocumentBody = ReturnType<typeof toDocumentBody>;
