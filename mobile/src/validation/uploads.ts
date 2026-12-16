import type { TFunction } from 'i18next';
import { z } from 'zod';

import { isUploadList, type UploadItem, uploadProblem } from '@/utils/uploads';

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
