import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, AppText, ListGroup, ListItem, ScreenContainer } from '@/components';

import { useStructureHubScreen } from '../hooks/useStructureHubScreen';

/** The organization structure: the group's organizations and this one's structure. */
export function StructureHubScreen() {
  const { t } = useTranslation();
  const screen = useStructureHubScreen();
  const title = t('modules.organizations.title');
  if (!screen.allowed) return <AccessDeniedScreen title={title} />;
  return (
    <ScreenContainer scroll title={title}>
      <AppText tone="secondary">{t('organizations.hub.intro')}</AppText>
      <ListGroup>
        {screen.sections.map((section) => (
          <ListItem
            key={section.key}
            title={section.title}
            icon={section.icon}
            onPress={section.open}
          />
        ))}
      </ListGroup>
    </ScreenContainer>
  );
}
