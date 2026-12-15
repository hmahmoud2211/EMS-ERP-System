import AsyncStorage from '@react-native-async-storage/async-storage';
import { act, renderHook } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import {
  Alert,
  type AlertButton,
  DevSettings,
  I18nManager,
  Platform,
  Settings,
} from 'react-native';

import {
  applyDirection,
  directionMatches,
  I18nProvider,
  type LanguageSwitch,
  type LanguageSwitchOptions,
  useLanguageSwitch,
  useNativeLanguage,
} from '@/localization';
import { usePreferencesStore } from '@/stores/preferencesStore';

import { applySystemLanguage } from '../direction';

function wrapper({ children }: { children: ReactNode }) {
  return <I18nProvider language="en">{children}</I18nProvider>;
}

/** Answers the confirmation dialog with the button at `index` (0 cancel, 1 confirm). */
function answerWith(index: number) {
  return jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons) => {
    (buttons as AlertButton[] | undefined)?.[index]?.onPress?.();
  });
}

async function switchTo(
  language: 'en' | 'ar',
  options?: LanguageSwitchOptions,
): Promise<LanguageSwitch> {
  const { result } = await renderHook(() => useLanguageSwitch(options), { wrapper });
  let outcome: LanguageSwitch | undefined;
  await act(async () => {
    outcome = await result.current(language);
  });
  return outcome as LanguageSwitch;
}

beforeEach(async () => {
  jest.replaceProperty(I18nManager, 'isRTL', false);
  jest.spyOn(I18nManager, 'forceRTL').mockImplementation(() => undefined);
  jest.spyOn(I18nManager, 'allowRTL').mockImplementation(() => undefined);
  jest.spyOn(DevSettings, 'reload').mockImplementation(() => undefined);
  jest.spyOn(Settings, 'set').mockImplementation(() => undefined);
  usePreferencesStore.setState({ language: 'en' });
  await AsyncStorage.clear();
});

afterEach(() => jest.restoreAllMocks());

describe('direction', () => {
  it('knows when the running direction is the language’s', () => {
    expect(directionMatches('en')).toBe(true);
    expect(directionMatches('ar')).toBe(false);
    jest.replaceProperty(I18nManager, 'isRTL', true);
    expect(directionMatches('ar')).toBe(true);
  });

  it('allows and forces RTL for Arabic, and turns both off for English', () => {
    applyDirection('ar');
    expect(I18nManager.allowRTL).toHaveBeenLastCalledWith(true);
    expect(I18nManager.forceRTL).toHaveBeenLastCalledWith(true);
    applyDirection('en');
    expect(I18nManager.allowRTL).toHaveBeenLastCalledWith(false);
    expect(I18nManager.forceRTL).toHaveBeenLastCalledWith(false);
  });

  it('tells iOS the language, and leaves Android alone', () => {
    applySystemLanguage('ar');
    expect(Settings.set).toHaveBeenCalledWith({ AppleLanguages: ['ar'] });
    jest.mocked(Settings.set).mockClear();
    jest.replaceProperty(Platform, 'OS', 'android');
    applySystemLanguage('ar');
    expect(Settings.set).not.toHaveBeenCalled();
  });
});

describe('useNativeLanguage', () => {
  it('passes on a choice, at the start and when it changes', async () => {
    usePreferencesStore.setState({ language: 'ar' });
    await renderHook(() => useNativeLanguage());
    expect(I18nManager.forceRTL).toHaveBeenLastCalledWith(true);
    expect(Settings.set).toHaveBeenLastCalledWith({ AppleLanguages: ['ar'] });

    await act(async () => usePreferencesStore.getState().setLanguage('en'));
    expect(I18nManager.forceRTL).toHaveBeenLastCalledWith(false);
    expect(Settings.set).toHaveBeenLastCalledWith({ AppleLanguages: ['en'] });
  });

  it('goes on following the device while nobody chose', async () => {
    usePreferencesStore.setState({ language: null });
    await renderHook(() => useNativeLanguage());
    expect(I18nManager.forceRTL).toHaveBeenCalled();
    expect(Settings.set).not.toHaveBeenCalled();
  });
});

describe('useLanguageSwitch', () => {
  it('switches at once when the direction stays the same', async () => {
    const alert = jest.spyOn(Alert, 'alert');

    expect(await switchTo('en')).toBe('switched');
    expect(alert).not.toHaveBeenCalled();
    expect(DevSettings.reload).not.toHaveBeenCalled();
  });

  it('asks before a change of direction, and changes nothing when cancelled', async () => {
    const alert = answerWith(0);

    expect(await switchTo('ar')).toBe('cancelled');
    expect(alert).toHaveBeenCalledWith(
      'Change the language?',
      'The app restarts to switch to العربية. Unsaved changes on this screen are lost.',
      expect.any(Array),
      expect.objectContaining({ cancelable: true }),
    );
    expect(usePreferencesStore.getState().language).toBe('en');
    expect(I18nManager.forceRTL).not.toHaveBeenCalled();
    expect(DevSettings.reload).not.toHaveBeenCalled();
  });

  it('saves the choice, sets RTL, and reloads once confirmed', async () => {
    answerWith(1);

    expect(await switchTo('ar')).toBe('restarting');
    expect(usePreferencesStore.getState().language).toBe('ar');
    const saved = JSON.parse((await AsyncStorage.getItem('ems.preferences')) ?? '{}');
    expect(saved.state.language).toBe('ar');
    expect(I18nManager.forceRTL).toHaveBeenCalledWith(true);
    expect(Settings.set).toHaveBeenCalledWith({ AppleLanguages: ['ar'] });
    expect(DevSettings.reload).toHaveBeenCalledTimes(1);
  });

  it('runs beforeApply first, in either case, and not when cancelled', async () => {
    const order: string[] = [];
    const beforeApply = jest.fn(async (next: string) => {
      order.push(`save ${next} while ${usePreferencesStore.getState().language}`);
    });

    expect(await switchTo('en', { beforeApply })).toBe('switched');
    answerWith(0);
    expect(await switchTo('ar', { beforeApply })).toBe('cancelled');
    answerWith(1);
    expect(await switchTo('ar', { beforeApply })).toBe('restarting');
    expect(order).toEqual(['save en while en', 'save ar while en']);
  });

  it('changes nothing and passes the error on when beforeApply fails', async () => {
    answerWith(1);
    const failure = new Error('not saved');

    await expect(switchTo('ar', { beforeApply: () => Promise.reject(failure) })).rejects.toBe(
      failure,
    );
    expect(usePreferencesStore.getState().language).toBe('en');
    expect(I18nManager.forceRTL).not.toHaveBeenCalled();
    expect(DevSettings.reload).not.toHaveBeenCalled();
  });
});
