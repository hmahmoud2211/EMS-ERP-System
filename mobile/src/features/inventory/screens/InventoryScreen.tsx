import { useTranslation } from 'react-i18next';

import { HubScreen } from '@/components';
import { useHubSections } from '@/hooks/useHubSections';

import { INVENTORY_LINKS } from '../constants/inventoryLinks';

/** The module's home: the stock, the catalogue with its scanner, and how both are set up. */
export function InventoryScreen() {
  const { t } = useTranslation();
  const hub = useHubSections(INVENTORY_LINKS);
  return (
    <HubScreen title={t('modules.inventory.title')} intro={t('inventory.hub.intro')} {...hub} />
  );
}
