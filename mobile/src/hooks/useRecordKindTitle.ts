import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import type { TranslationKey } from '@/localization';

/** What a kind of record is called, from the API's type, such as `finance.journal_entry`
 * (`records.kinds.<type>`); one the app doesn't know yet shows its type. */
export function useRecordKindTitle(): (type: string) => string {
  const { t, i18n } = useTranslation();
  return useCallback(
    (type) => {
      const key = `records.kinds.${type}`;
      return i18n.exists(key) ? t(key as TranslationKey) : type;
    },
    [t, i18n],
  );
}
