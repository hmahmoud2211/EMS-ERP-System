import { useTranslation } from 'react-i18next';

import { HubScreen } from '@/components';

import { useSettingsHubScreen } from '../hooks/useSettingsHubScreen';

/** The organization's settings: how it works, and how its documents are numbered and kept. */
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
