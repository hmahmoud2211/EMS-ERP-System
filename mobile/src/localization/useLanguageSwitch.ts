import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import { Alert } from 'react-native';

import { useConfirm } from '@/hooks/useConfirm';
import { savePreferencesNow, usePreferencesStore } from '@/stores/preferencesStore';

import { applyDirection, applySystemLanguage, directionMatches, reloadApp } from './direction';
import type { Language } from './languages';

export type LanguageSwitch = 'switched' | 'cancelled' | 'restarting' | 'reopen';

export interface LanguageSwitchOptions {
  /**
   * Runs once the user has agreed and before anything changes, such as saving the language on
   * the account. When it throws, the language stays as it was and the error reaches the caller.
   */
  beforeApply?: (next: Language) => Promise<unknown>;
}

/**
 * Switches the interface language (D-008). Text changes at once. A change of direction asks
 * first, saves the choice, sets the direction, and reloads; where the app can't reload itself,
 * the user is asked to reopen it.
 */
export function useLanguageSwitch({ beforeApply }: LanguageSwitchOptions = {}): (
  next: Language,
) => Promise<LanguageSwitch> {
  const { t } = useTranslation();
  const setLanguage = usePreferencesStore((state) => state.setLanguage);
  const confirm = useConfirm();
  return useCallback(
    async (next) => {
      if (directionMatches(next)) {
        await beforeApply?.(next);
        setLanguage(next);
        return 'switched';
      }
      const language = t(`language.names.${next}`);
      const confirmed = await confirm({
        title: t('language.switchTitle'),
        message: t('language.switchMessage', { language }),
        confirmLabel: t('language.switchConfirm'),
      });
      if (!confirmed) return 'cancelled';
      await beforeApply?.(next);
      setLanguage(next);
      await savePreferencesNow();
      applyDirection(next);
      applySystemLanguage(next);
      if (reloadApp()) return 'restarting';
      Alert.alert(t('language.reopenTitle'), t('language.reopenMessage', { language }));
      return 'reopen';
    },
    [beforeApply, confirm, setLanguage, t],
  );
}
