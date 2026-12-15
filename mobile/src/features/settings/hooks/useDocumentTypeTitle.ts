import { useTranslation } from 'react-i18next';

import type { TranslationKey } from '@/localization';

/** What a numbered kind of document is called (`settings.sequences.types.<code>`); a kind the app
 * doesn't know yet shows its code. */
export function useDocumentTypeTitle(): (documentType: string) => string {
  const { t, i18n } = useTranslation();
  return (documentType) => {
    const key = `settings.sequences.types.${documentType}`;
    return i18n.exists(key) ? t(key as TranslationKey) : documentType;
  };
}
