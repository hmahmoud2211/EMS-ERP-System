import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import { idempotencyHeaders, isApiError, newIdempotencyKey } from '@/api';
import { type ActionHeaders } from '@/hooks/useActionKey';
import { useConfirm } from '@/hooks/useConfirm';

/** The number of the customer that has the name already, from the API's refusal (D-121). */
function takenBy(error: unknown): string | null {
  if (!isApiError(error) || error.code !== 'crm.customer_exists') return null;
  return String(error.details[0]?.params.number ?? '');
}

/**
 * Sends what makes or renames a customer. If one of that name is kept already, it asks whether
 * they are two, and only then keeps both; otherwise the form says what the API said.
 */
export function useSameName() {
  const { t } = useTranslation();
  const confirm = useConfirm();
  return useCallback(
    async <Result>(
      send: (allow: { allow_same_name: boolean }, headers?: ActionHeaders) => Promise<Result>,
      headers?: ActionHeaders,
    ): Promise<Result> => {
      try {
        return await send({ allow_same_name: false }, headers);
      } catch (error) {
        const number = takenBy(error);
        if (number === null) throw error;
        const another = await confirm({
          title: t('crm.customers.sameTitle'),
          message: t('crm.customers.sameMessage', { number }),
          confirmLabel: t('crm.customers.sameConfirm'),
        });
        if (!another) throw error;
        return send({ allow_same_name: true }, idempotencyHeaders(newIdempotencyKey()));
      }
    },
    [t, confirm],
  );
}
