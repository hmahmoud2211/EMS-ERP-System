import Constants from 'expo-constants';
import { useTranslation } from 'react-i18next';

import { apiClient, serverHost } from '@/api';

/** What support asks for (SCREEN_INVENTORY §2): the app's version, the build, and the server. */
export function useAboutScreen() {
  const { t } = useTranslation();
  return {
    appName: Constants.expoConfig?.name ?? '',
    version: Constants.expoConfig?.version ?? null,
    build: t(__DEV__ ? 'about.development' : 'about.release'),
    server: serverHost(apiClient.defaults.baseURL ?? ''),
  };
}
