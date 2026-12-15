import { useTranslation } from 'react-i18next';

import { HubScreen } from '@/components';

import { useFinanceHubScreen } from '../hooks/useFinanceHubScreen';

/** The finance module's home: the ledger first, then its set-up. */
export function FinanceHubScreen() {
  const { t } = useTranslation();
  const screen = useFinanceHubScreen();
  return (
    <HubScreen
      title={t('modules.finance.title')}
      intro={t('finance.hub.intro')}
      allowed={screen.allowed}
      sections={screen.sections}
    />
  );
}
