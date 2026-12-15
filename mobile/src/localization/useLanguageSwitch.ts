import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import { Alert } from 'react-native';

import { savePreferencesNow, usePreferencesStore } from '@/stores/preferencesStore';

import { applyDirection, directionMatches, reloadApp } from './direction';
import type { Language } from './languages';

export type LanguageSwitch = 'switched' | 'cancelled' | 'restarting' | 'reopen';

/**
 * Switches the interface language (D-008). Text changes at once. A change of direction asks
 * first, saves the choice, sets the direction, and reloads; where the app can't reload itself,
 * the user is asked to reopen it.
 */
export function useLanguageSwitch(): (next: Language) => Promise<LanguageSwitch> {
  const { t } = useTranslation();
  const setLanguage = usePreferencesStore((state) => state.setLanguage);
  return useCallback(
    async (next) => {
      if (directionMatches(next)) {
        setLanguage(next);
        return 'switched';
      }
      const language = t(`language.names.${next}`);
      const confirmed = await new Promise<boolean>((resolve) =>
        Alert.alert(
          t('language.switchTitle'),
          t('language.switchMessage', { language }),
          [
            { text: t('actions.cancel'), style: 'cancel', onPress: () => resolve(false) },
            { text: t('language.switchConfirm'), onPress: () => resolve(true) },
          ],
          { cancelable: true, onDismiss: () => resolve(false) },
        ),
      );
      if (!confirmed) return 'cancelled';
      setLanguage(next);
      await savePreferencesNow();
      applyDirection(next);
      if (reloadApp()) return 'restarting';
      Alert.alert(t('language.reopenTitle'), t('language.reopenMessage', { language }));
      return 'reopen';
    },
    [setLanguage, t],
  );
}
