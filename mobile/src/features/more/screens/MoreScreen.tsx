import { useTranslation } from 'react-i18next';

import {
  AppButton,
  ListGroup,
  ListItem,
  LoadingState,
  ScreenContainer,
  SelectField,
} from '@/components';
import { TabHeader } from '@/navigation/TabHeader';

import { AccountCard } from '../components/AccountCard';
import { useMoreScreen } from '../hooks/useMoreScreen';

/** The Profile tab: the account, where it works, and how the app behaves for it. */
export function MoreScreen() {
  const { t } = useTranslation();
  const more = useMoreScreen();
  if (!more.summary) return <LoadingState />;
  const { displayName, email, organizationName } = more.summary;
  return (
    <ScreenContainer scroll inTabs header={<TabHeader title={t('nav.tabs.more')} />}>
      <AccountCard name={displayName} email={email} onPress={more.openProfile} />
      <ListGroup>
        {more.organizations.length > 1 ? (
          <SelectField
            variant="stackedRow"
            icon="office-building-outline"
            label={t('more.organization')}
            value={more.activeOrganizationId}
            options={more.organizations}
            onChange={more.switchOrganization}
          />
        ) : (
          <ListItem
            title={t('more.organization')}
            subtitle={organizationName ?? t('home.noOrganization')}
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
