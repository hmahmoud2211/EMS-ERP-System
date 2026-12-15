import { useTranslation } from 'react-i18next';

import { StateMessage } from './StateMessage';

/** The user lacks the permission for this screen. No action: asking for access is a request. */
export function AccessDeniedState() {
  const { t } = useTranslation();
  return (
    <StateMessage
      icon="lock-outline"
      title={t('states.accessDeniedTitle')}
      message={t('states.accessDeniedMessage')}
    />
  );
}
