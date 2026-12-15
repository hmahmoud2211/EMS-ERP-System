import { useMemo } from 'react';

import { usePreferencesStore } from '@/stores/preferencesStore';

import { deviceLanguage, type Language } from './languages';

/** The interface language: the user's choice, else the device's (English if unsupported). */
export function useLanguage(): Language {
  const chosen = usePreferencesStore((state) => state.language);
  return useMemo(() => chosen ?? deviceLanguage(), [chosen]);
}

/** The interface language outside React, such as for the API's `Accept-Language`. */
export function currentLanguage(): Language {
  return usePreferencesStore.getState().language ?? deviceLanguage();
}
