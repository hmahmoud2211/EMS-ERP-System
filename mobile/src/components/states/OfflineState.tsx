import { useTranslation } from 'react-i18next';

import { StateMessage } from './StateMessage';

/** Nothing loaded yet, and the device is offline: the request resumes on reconnecting. */
export function OfflineState() {
  const { t } = useTranslation();
  return (
    <StateMessage
      icon="cloud-off-outline"
      title={t('states.offlineTitle')}
      message={t('states.offlineMessage')}
    />
  );
}
