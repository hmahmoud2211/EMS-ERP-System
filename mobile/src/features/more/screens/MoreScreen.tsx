import { useTranslation } from 'react-i18next';

import {
  AppAvatar,
  AppButton,
  AppText,
  ListGroup,
  ListItem,
  LoadingState,
  ScreenContainer,
  SelectField,
} from '@/components';
import type { ModuleEntry } from '@/config/modules';

import { useMoreScreen } from '../hooks/useMoreScreen';

export function MoreScreen() {
  const { t } = useTranslation();
  const more = useMoreScreen();
  if (!more.summary) return <LoadingState />;
  const moduleRow = (entry: ModuleEntry) => (
    <ListItem
      key={entry.id}
      title={t(entry.titleKey)}
      icon={entry.icon}
      onPress={() => more.openModule(entry)}
    />
  );
  return (
    <ScreenContainer scroll inTabs>
      <AppText variant="headline" accessibilityRole="header">
        {t('nav.tabs.more')}
      </AppText>
      <ListGroup>
        <ListItem
          title={more.summary.displayName}
          subtitle={more.summary.email}
          leading={<AppAvatar name={more.summary.displayName} />}
          onPress={more.openProfile}
          accessibilityLabel={t('more.profileLabel', { name: more.summary.displayName })}
        />
      </ListGroup>
      <ListGroup>
        {more.organizations.length > 1 ? (
          <SelectField
            variant="row"
            icon="office-building-outline"
            label={t('more.organization')}
            value={more.activeOrganizationId}
            options={more.organizations}
            onChange={more.switchOrganization}
          />
        ) : (
          <ListItem
            title={t('more.organization')}
            value={more.summary.organizationName ?? t('home.noOrganization')}
            icon="office-building-outline"
          />
        )}
      </ListGroup>
      <ListGroup title={t('more.settings')}>
        <ListItem
          title={t('preferences.title')}
          icon="tune-variant"
          onPress={more.openPreferences}
        />
        <ListItem
          title={t('security.title')}
          icon="shield-account-outline"
          onPress={more.openSecurity}
        />
      </ListGroup>
      <ListGroup title={t('more.workspace')}>{more.workspace.map(moduleRow)}</ListGroup>
      <ListGroup title={t('more.administration')}>{more.administration.map(moduleRow)}</ListGroup>
      <ListGroup>
        <ListItem title={t('about.title')} icon="information-outline" onPress={more.openAbout} />
      </ListGroup>
      <AppButton
        label={t('actions.signOut')}
        onPress={more.confirmSignOut}
        variant="destructive"
        icon="logout"
      />
    </ScreenContainer>
  );
}
