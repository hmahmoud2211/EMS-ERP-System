import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage } from '@/api';
import { type SelectOption, useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { type MeChanges, useUpdateMeMutation } from '@/hooks/useUpdateMeMutation';
import {
  deviceTimeZone,
  type DigitStyle,
  isolateLtr,
  type Language,
  LANGUAGES,
  useLanguage,
  useLanguageSwitch,
} from '@/localization';
import { usePreferencesStore } from '@/stores/preferencesStore';
import type { ThemePreference } from '@/theme';

import { timeZoneLabel } from '../utils/timeZoneLabel';

const THEMES: readonly ThemePreference[] = ['system', 'light', 'dark'];
const DIGITS: readonly DigitStyle[] = ['latn', 'arab'];

/**
 * Preferences (SCREEN_INVENTORY §2). The language, theme, and time zone are saved on the account,
 * so emails and other devices follow them; the digits stay on this device (D-083).
 */
export function usePreferencesScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const language = useLanguage();
  const account = useBootstrapQuery().data?.user;
  const update = useUpdateMeMutation();
  const deviceTheme = usePreferencesStore((state) => state.themePreference);
  const setThemePreference = usePreferencesStore((state) => state.setThemePreference);
  const digits = usePreferencesStore((state) => state.digits);
  const setDigits = usePreferencesStore((state) => state.setDigits);
  const save = (changes: MeChanges) => update.mutateAsync(changes);
  const switchLanguage = useLanguageSwitch({
    beforeApply: (next) => save({ preferred_locale: next }),
  });
  const report = (error: unknown) => toast(apiErrorMessage(error, t));
  const theme = THEMES.find((value) => value === account?.theme_preference) ?? deviceTheme;
  return {
    language,
    languages: LANGUAGES.map((value) => ({ value, label: t(`language.names.${value}`) })),
    changeLanguage: (next: Language) => {
      if (next !== language) switchLanguage(next).catch(report);
    },
    theme,
    themes: THEMES.map((value) => ({ value, label: t(`preferences.themes.${value}`) })),
    changeTheme: (next: ThemePreference) => {
      save({ theme_preference: next })
        .then(() => setThemePreference(next))
        .catch(report);
    },
    timeZone: account?.timezone
      ? isolateLtr(timeZoneLabel(account.timezone))
      : t('preferences.deviceTimeZone', { zone: isolateLtr(timeZoneLabel(deviceTimeZone())) }),
    openTimeZone: () => router.push(ROUTES.timeZone),
    /** Only Arabic text has a choice of digits. */
    showDigits: language === 'ar',
    digits,
    digitStyles: DIGITS.map((value): SelectOption<DigitStyle> => ({
      value,
      label: t(`digits.${value}`),
    })),
    changeDigits: setDigits,
    saving: update.isPending,
  };
}
