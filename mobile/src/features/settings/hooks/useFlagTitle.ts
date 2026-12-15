import { useTranslation } from 'react-i18next';

import { useModuleTitle } from '@/hooks/useModuleTitle';
import type { TranslationKey } from '@/localization';

const MODULE_FLAG = 'module.';

/**
 * A flag's name (`settings.flags.names.<key>`); a module's flag is named after the module, and a
 * flag the app doesn't know yet shows its key.
 */
export function useFlagTitle(): (key: string) => string {
  const { t, i18n } = useTranslation();
  const moduleTitle = useModuleTitle();
  return (key) => {
    const name = `settings.flags.names.${key}`;
    if (i18n.exists(name)) return t(name as TranslationKey);
    if (key.startsWith(MODULE_FLAG)) {
      return t('settings.flags.module', { module: moduleTitle(key.slice(MODULE_FLAG.length)) });
    }
    return key;
  };
}
