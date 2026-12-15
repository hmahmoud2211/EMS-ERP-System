import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  AppCard,
  AppText,
  DetailRow,
  IdentityHeader,
  QueryState,
  ScreenContainer,
  StatusBadge,
} from '@/components';

import { SuspendUserSheet } from '../components/SuspendUserSheet';
import { UserStateBadge } from '../components/UserStateBadge';
import { useUserScreen } from '../hooks/useUserScreen';

export function UserScreen() {
  const { t } = useTranslation();
  const screen = useUserScreen();
  const { user, actions } = screen;
  const title = user?.name ?? t('users.title');
  if (!screen.allowed) return <AccessDeniedScreen title={title} />;
  if (!user || !actions) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={screen.query} />
      </ScreenContainer>
    );
  }
  const yesNo = (on: boolean) => t(on ? 'users.detail.on' : 'users.detail.off');
  return (
    <ScreenContainer scroll title={title}>
      <IdentityHeader name={user.name} detail={user.email}>
        <UserStateBadge state={user.state} />
      </IdentityHeader>
      {(user.lockedUntil || user.mustChange) && (
        <AppCard>
          {user.lockedUntil && <AppText>{user.lockedUntil}</AppText>}
          {user.mustChange && <AppText>{t('users.detail.mustChange')}</AppText>}
        </AppCard>
      )}
      {user.suspendedReason && (
        <AppCard title={t('users.detail.suspendedReason')}>
          <AppText>{user.suspendedReason}</AppText>
        </AppCard>
      )}
      <AppCard title={t('users.detail.status')}>
        <DetailRow label={t('users.detail.twoStep')}>
          <StatusBadge label={yesNo(user.twoStep)} tone={user.twoStep ? 'success' : 'neutral'} />
        </DetailRow>
        <DetailRow label={t('users.detail.emailStatus')}>
          <StatusBadge
            label={t(user.emailVerified ? 'users.detail.verified' : 'users.detail.notVerified')}
            tone={user.emailVerified ? 'success' : 'warning'}
          />
        </DetailRow>
        <DetailRow label={t('users.detail.lastSignIn')} value={user.lastSignIn} />
        <DetailRow label={t('users.detail.passwordChanged')} value={user.passwordChanged} />
      </AppCard>
      <AppCard title={t('users.detail.account')}>
        <DetailRow label={t('users.detail.type')} value={user.type} />
        <DetailRow label={t('users.fields.phone')} value={user.phone} ltr />
        <DetailRow label={t('users.fields.language')} value={user.language} />
        <DetailRow label={t('users.detail.timeZone')} value={user.timeZone} />
        <DetailRow label={t('users.detail.created')} value={user.created} />
      </AppCard>
      <ActionList title={t('users.actions.title')} items={actions.items} />
      <SuspendUserSheet
        name={user.name}
        visible={actions.suspend.visible}
        onClose={actions.suspend.close}
        onSuspend={actions.suspend.submit}
      />
    </ScreenContainer>
  );
}
