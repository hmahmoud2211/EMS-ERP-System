import { useTranslation } from 'react-i18next';

import { HubScreen } from '@/components';

import { useStructureHubScreen } from '../hooks/useStructureHubScreen';

/** The organization structure: the group's organizations and this one's structure. */
export function StructureHubScreen() {
  const { t } = useTranslation();
  const screen = useStructureHubScreen();
  return (
    <HubScreen
      title={t('modules.organizations.title')}
      intro={t('organizations.hub.intro')}
      allowed={screen.allowed}
      sections={screen.sections}
    />
  );
}
