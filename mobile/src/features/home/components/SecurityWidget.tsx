import { useTranslation } from 'react-i18next';

import { DashboardWidget, DetailRow, StatusBadge } from '@/components';

import { useSecurityWidget } from '../hooks/useSecurityWidget';

export function SecurityWidget() {
  const { t } = useTranslation();
  const widget = useSecurityWidget();
  return (
    <DashboardWidget
      title={t('home.widgets.security')}
      icon="shield-account-outline"
      onPress={widget.open}
      loading={widget.loading}
      error={widget.error}
      onRetry={widget.retry}
    >
      <DetailRow label={t('security.mfa.title')}>
        <StatusBadge
          label={t(widget.mfaOn ? 'security.mfa.on' : 'security.mfa.off')}
          tone={widget.mfaOn ? 'success' : 'warning'}
        />
      </DetailRow>
      <DetailRow label={t('profile.email')}>
        <StatusBadge
          label={t(widget.emailVerified ? 'profile.verified' : 'profile.notVerified')}
          tone={widget.emailVerified ? 'success' : 'warning'}
        />
      </DetailRow>
      <DetailRow label={t('security.sessions.title')} value={widget.devices} />
    </DashboardWidget>
  );
}
