import { useTranslation } from 'react-i18next';

import { HubScreen } from '@/components';

import { useSettingsHubScreen } from '../hooks/useSettingsHubScreen';

/** The organization's settings: modules, feature flags, password policy, and branding. */
export function SettingsHubScreen() {
  const { t } = useTranslation();
  const screen = useSettingsHubScreen();
  return (
    <HubScreen
      title={t('modules.settings.title')}
      intro={t('settings.hub.intro')}
      allowed={screen.allowed}
      sections={screen.sections}
    />
  );
}
