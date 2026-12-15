import { DevSettings, I18nManager, Platform, Settings } from 'react-native';

import { directionOf, type Language } from './languages';

/** Whether the running layout direction is the language's. */
export function directionMatches(language: Language): boolean {
  return (directionOf(language) === 'rtl') === I18nManager.isRTL;
}

/**
 * Sets the language's direction for the next start of the JavaScript runtime. English also turns
 * RTL off, so an Arabic device can still show the English layout.
 */
export function applyDirection(language: Language): void {
  const rtl = directionOf(language) === 'rtl';
  I18nManager.allowRTL(rtl);
  I18nManager.forceRTL(rtl);
}

/**
 * Tells iOS which language the user chose, for the app's next start. The system's own parts, such
 * as the date picker's month, take their direction from it, not from React Native's. Call it only
 * with a choice: the app would stop following the device's language.
 */
export function applySystemLanguage(chosen: Language): void {
  if (Platform.OS === 'ios') Settings.set({ AppleLanguages: [chosen] });
}

/**
 * Reloads the app so a new direction takes effect. Release builds can't reload themselves
 * without an update server (D-078): it returns false, and the user is asked to reopen the app.
 */
export function reloadApp(): boolean {
  if (!__DEV__) return false;
  DevSettings.reload();
  return true;
}
