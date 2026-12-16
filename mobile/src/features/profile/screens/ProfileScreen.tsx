import { useTranslation } from 'react-i18next';

import {
  ActionBar,
  AppButton,
  AppCard,
  AppText,
  DetailRow,
  IdentityHeader,
  FormErrorMessage,
  ListGroup,
  ListItem,
  LoadingState,
  ScreenContainer,
  StatusBadge,
} from '@/components';

import { useProfileScreen } from '../hooks/useProfileScreen';

export function ProfileScreen() {
  const { t } = useTranslation();
  const profile = useProfileScreen();
  if (!profile) return <LoadingState />;
  return (
    <ScreenContainer
      scroll
      title={t('profile.title')}
      footer={
        <ActionBar>
          <AppButton
            label={t('profile.editContact')}
            onPress={profile.editContact}
            variant="secondary"
            icon="pencil-outline"
          />
        </ActionBar>
      }
    >
      <IdentityHeader name={profile.name} detail={profile.email} />
      {profile.openEmployment && (
        <ListGroup>
          <ListItem
            title={t('employees.own.open')}
            subtitle={t('employees.own.openHint')}
            icon="badge-account-horizontal-outline"
            onPress={profile.openEmployment}
          />
        </ListGroup>
      )}
      <AppCard title={t('profile.contact')}>
        <DetailRow label={t('profile.email')} value={profile.email} ltr />
        <DetailRow label={t('profile.emailStatus')}>
          <StatusBadge
            label={t(profile.emailVerified ? 'profile.verified' : 'profile.notVerified')}
            tone={profile.emailVerified ? 'success' : 'warning'}
          />
        </DetailRow>
        <DetailRow label={t('profile.phone')} value={profile.phone} ltr />
      </AppCard>
      {!profile.emailVerified && (
        <AppCard title={t('profile.verifyTitle')}>
          <AppText>{t('profile.verifyMessage')}</AppText>
          {profile.resendError ? <FormErrorMessage message={profile.resendError} /> : null}
          <AppButton
            label={t('profile.sendLink')}
            onPress={profile.resendVerification}
            loading={profile.resending}
            variant="secondary"
          />
        </AppCard>
      )}
      <AppCard title={t('profile.account')}>
        <DetailRow label={t('profile.accountType')} value={profile.accountType} />
        <DetailRow label={t('profile.language')} value={profile.language} />
        <DetailRow label={t('profile.timeZone')} value={profile.timeZone} ltr />
        <DetailRow label={t('profile.lastSignIn')} value={profile.lastSignIn} />
        <DetailRow label={t('profile.passwordChanged')} value={profile.passwordChanged} />
      </AppCard>
    </ScreenContainer>
  );
}
