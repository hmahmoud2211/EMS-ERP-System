import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import { useSameName } from '@/hooks/useSameName';

/** Asks before a second customer of the same name is kept (D-121). */
export function useSameCustomer() {
  const { t } = useTranslation();
  const question = useCallback(
    (number: string) => ({
      title: t('crm.customers.sameTitle'),
      message: t('crm.customers.sameMessage', { number }),
      confirmLabel: t('crm.customers.sameConfirm'),
    }),
    [t],
  );
  return useSameName({ code: 'crm.customer_exists', question });
}
