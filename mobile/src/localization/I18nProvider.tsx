import { type ReactNode, useEffect, useState } from 'react';
import { I18nextProvider } from 'react-i18next';

import { createI18n } from './i18n';
import type { Language } from './languages';

interface I18nProviderProps {
  language: Language;
  children: ReactNode;
}

/** Text follows `language` at once; a change of direction also needs a reload (D-008). */
export function I18nProvider({ language, children }: I18nProviderProps) {
  const [i18n] = useState(() => createI18n(language));
  useEffect(() => {
    if (i18n.language !== language) void i18n.changeLanguage(language);
  }, [i18n, language]);
  return <I18nextProvider i18n={i18n}>{children}</I18nextProvider>;
}
