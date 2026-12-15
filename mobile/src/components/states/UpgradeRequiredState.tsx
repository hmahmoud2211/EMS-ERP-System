import { useTranslation } from 'react-i18next';

import { StateMessage } from './StateMessage';

/** The API refused this app version (`426`): nothing works until the app is updated. */
export function UpgradeRequiredState() {
  const { t } = useTranslation();
  return (
    <StateMessage
      icon="update"
      title={t('states.upgradeTitle')}
      message={t('states.upgradeMessage')}
    />
  );
}
