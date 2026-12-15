import { useTranslation } from 'react-i18next';

import type { TranslationKey } from '@/localization';

/** A module's title (`modules.<id>.title`), or its id while the app doesn't know it yet. */
export function useModuleTitle(): (moduleId: string) => string {
  const { t, i18n } = useTranslation();
  return (moduleId) => {
    const key = `modules.${moduleId}.title`;
    return i18n.exists(key) ? t(key as TranslationKey) : moduleId;
  };
}
