import { useCallback } from 'react';

import type { RecordOption } from '@/api';
import { useLocalizedName } from '@/localization';

export interface NamedRecord {
  id: string;
  code: string;
  name_en: string | null;
  name_ar: string | null;
}

/** Shows a record with a code and names as a picker's option: its name in the interface
 * language, with its code. */
export function useRecordOption() {
  const name = useLocalizedName();
  return useCallback(
    (record: NamedRecord): RecordOption => ({
      id: record.id,
      label: name(record.name_en, record.name_ar),
      description: record.code,
    }),
    [name],
  );
}
