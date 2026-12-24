import { useTranslation } from 'react-i18next';

import { HubScreen } from '@/components';
import { useHubSections } from '@/hooks/useHubSections';

import { PROCUREMENT_LINKS } from '../constants/procurementLinks';

/** The module's home: what is being purchased, and the suppliers. */
export function ProcurementScreen() {
  const { t } = useTranslation();
  const hub = useHubSections(PROCUREMENT_LINKS);
  return (
    <HubScreen title={t('modules.procurement.title')} intro={t('procurement.hub.intro')} {...hub} />
  );
}
