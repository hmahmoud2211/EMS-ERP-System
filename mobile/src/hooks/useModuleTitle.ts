import { useTranslation } from 'react-i18next';

import type { TranslationKey } from '@/localization';

/** A module's title, or its id while the app doesn't know it yet: `employee_services` is under
 * `modules.employeeServices.title`. */
export function useModuleTitle(): (moduleId: string) => string {
  const { t, i18n } = useTranslation();
  return (moduleId) => {
    const name = moduleId.replace(/_([a-z])/g, (_, letter: string) => letter.toUpperCase());
    const key = `modules.${name}.title`;
    return i18n.exists(key) ? t(key as TranslationKey) : moduleId;
  };
}
