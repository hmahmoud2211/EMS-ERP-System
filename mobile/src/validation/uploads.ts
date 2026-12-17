import type { TFunction } from 'i18next';
import { z } from 'zod';

import { isUploadList, type UploadItem, uploadProblem } from '@/utils/uploads';

/** The most files that the API takes for one record. */
export const MAX_FILES = 10;

/** The API's errors about `file_ids`, or one of them, as those of the form's field with the
 * files (`withRenamedFields`). */
export function filesAs(field: string): (name: string) => string {
  return (name) => (name.startsWith('file_ids') ? field : name);
}

/** The files of a `FormFileUpload`: the form waits for those on their way, and one that failed
 * has to be tried again or taken out. `required` asks for one at least. */
export function uploadedFiles(t: TFunction, { required = false } = {}) {
  return z.custom<UploadItem[]>(isUploadList).superRefine((items, context) => {
    const problem = uploadProblem(items);
    const message =
      problem === 'uploading'
        ? t('validation.uploading')
        : problem === 'failed'
          ? t('validation.uploadFailed')
          : required && items.length === 0
            ? t('validation.required')
            : null;
    if (message !== null) context.addIssue({ code: 'custom', message });
  });
}
