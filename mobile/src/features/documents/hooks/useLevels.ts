import { useTranslation } from 'react-i18next';

import type { SelectOption } from '@/components';
import { usePermissions } from '@/permissions';

import type { Confidentiality } from '../api/documentsApi';
import { LEVELS } from '../utils/documentStatuses';

// What opens each level besides `documents.view` (`OPENED_BY` in the API's `access.py`).
const OPENED_BY: Partial<Record<Confidentiality, readonly string[]>> = {
  confidential: ['documents.confidential.view', 'documents.restricted.view'],
  restricted: ['documents.restricted.view'],
};

/** The levels to choose from: every one for a document, as its owner always reads it; those the
 * user may see for a folder, or only the ones `seen` (the API refuses the others). */
export function useLevels({ seenOnly = false } = {}): SelectOption<Confidentiality>[] {
  const { t } = useTranslation();
  const { can } = usePermissions();
  return LEVELS.filter((level) => !seenOnly || (OPENED_BY[level]?.some(can) ?? true)).map(
    (level) => ({ value: level, label: t(`documents.levels.${level}`) }),
  );
}
