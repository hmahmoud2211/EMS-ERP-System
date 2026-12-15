import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  AppCard,
  AppText,
  DetailRow,
  ListGroup,
  ListItem,
  QueryState,
  ScreenContainer,
} from '@/components';

import { useRoleScreen } from '../hooks/useRoleScreen';

/** A role: what it is, then every permission it grants, grouped by module. */
export function RoleScreen() {
  const { t } = useTranslation();
  const screen = useRoleScreen();
  const { role } = screen;
  const title = role?.title ?? t('access.roles.title');
  if (!screen.allowed) return <AccessDeniedScreen title={title} />;
  if (!role) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={screen.query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      <AppCard>
        <DetailRow label={t('access.role.code')} value={role.code} ltr />
        <DetailRow label={t('access.role.kind')} value={role.kind} />
        <DetailRow label={t('access.role.userType')} value={role.userType} />
        <DetailRow
          label={t('access.role.requiresMfa')}
          value={t(role.requiresMfa ? 'values.on' : 'values.off')}
        />
        {role.readOnly && <AppText tone="secondary">{t('access.role.readOnly')}</AppText>}
      </AppCard>
      <ActionList title={t('actions.title')} items={role.actions} />
      {role.catalogue.data ? (
        role.sections.length === 0 ? (
          <AppCard title={t('access.role.permissions')}>
            <AppText tone="secondary">{t('access.role.noPermissions')}</AppText>
          </AppCard>
        ) : (
          role.sections.map((section) => (
            <ListGroup key={section.title} title={section.title}>
              {section.rows.map((row) => (
                <ListItem key={row.key} title={row.title} subtitle={row.reach} />
              ))}
            </ListGroup>
          ))
        )
      ) : (
        <QueryState query={role.catalogue} />
      )}
    </ScreenContainer>
  );
}
