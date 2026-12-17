import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  AppSwitch,
  AppText,
  EmptyState,
  ListGroup,
  QueryState,
  ScreenContainer,
} from '@/components';

import { useModuleSettingsScreen } from '../hooks/useModuleSettingsScreen';

/** Which modules the organization uses (MODULE_REGISTRY §3). */
export function ModuleSettingsScreen() {
  const { t } = useTranslation();
  const screen = useModuleSettingsScreen();
  if (!screen.allowed) return <AccessDeniedScreen title={screen.title} />;
  if (!screen.query.data) {
    return (
      <ScreenContainer title={screen.title}>
        <QueryState query={screen.query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={screen.title}>
      <AppText tone="secondary">{t('settings.modules.intro')}</AppText>
      {screen.rows.length === 0 ? (
        <EmptyState title={t('settings.modules.empty')} />
      ) : (
        <ListGroup>
          {screen.rows.map((row) => (
            <AppSwitch
              key={row.key}
              variant="row"
              label={row.label}
              value={row.enabled}
              description={row.description}
              disabled={row.disabled}
              onValueChange={row.onValueChange}
            />
          ))}
        </ListGroup>
      )}
    </ScreenContainer>
  );
}
