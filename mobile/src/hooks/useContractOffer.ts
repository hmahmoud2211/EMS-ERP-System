import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { usePermissions } from '@/permissions';

type ContractSource = { quotationId: string } | { tenderId: string };

/**
 * "Make a contract" from what a customer agreed to (D-130): an accepted quotation or a won tender,
 * for whoever may make one. Shared, as sales and tenders may not reach contracts (Rule §7). It is
 * made once; the contract's form says if it already was.
 */
export function useContractOffer(): (source: ContractSource) => ActionItem[] {
  const { t } = useTranslation();
  const { can, moduleOn } = usePermissions();
  const offered = moduleOn('contracts') && can('contracts.create');
  return (source) =>
    offered
      ? [
          {
            key: 'contract',
            label: t('contracts.actions.make'),
            icon: 'file-certificate-outline',
            onPress: () => router.push({ pathname: ROUTES.newCustomerContract, params: source }),
          },
        ]
      : [];
}
