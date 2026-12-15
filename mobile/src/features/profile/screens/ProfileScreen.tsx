import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import {
  ActionBar,
  AppAvatar,
  AppButton,
  AppCard,
  AppText,
  DetailRow,
  FormErrorMessage,
  LoadingState,
  LtrText,
  ScreenContainer,
  StatusBadge,
} from '@/components';
import { createStyles } from '@/theme';

import { useProfileScreen } from '../hooks/useProfileScreen';

export function ProfileScreen() {
  const { t } = useTranslation();
  const styles = useStyles();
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
      <View style={styles.identity}>
        <AppAvatar name={profile.name} size="md" />
        <View style={styles.names}>
          <AppText variant="title" accessibilityRole="header">
            {profile.name}
          </AppText>
          <LtrText tone="secondary">{profile.email}</LtrText>
        </View>
      </View>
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

const useStyles = createStyles(({ spacing }) => ({
  identity: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  names: { flex: 1, gap: spacing.xxs },
}));
