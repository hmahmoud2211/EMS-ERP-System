import { useTranslation } from 'react-i18next';

import { HubScreen } from '@/components';

import { useAuditHubScreen } from '../hooks/useAuditHubScreen';

/** The audit trail: the log, login history, and security events the user may read. */
export function AuditHubScreen() {
  const { t } = useTranslation();
  const screen = useAuditHubScreen();
  return (
    <HubScreen
      title={t('modules.audit.title')}
      intro={t('audit.hub.intro')}
      allowed={screen.allowed}
      sections={screen.sections}
    />
  );
}
