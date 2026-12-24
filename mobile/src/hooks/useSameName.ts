import { useCallback } from 'react';

import { idempotencyHeaders, isApiError, newIdempotencyKey } from '@/api';
import { type ActionHeaders } from '@/hooks/useActionKey';
import { type ConfirmOptions, useConfirm } from '@/hooks/useConfirm';

export interface SameNameOptions {
  /** The API's refusal of a name that another record has, such as `crm.customer_exists`. */
  code: string;
  /** The question, once it is known which record has the name. */
  question: (number: string) => ConfirmOptions;
}

/** The number of the record that has the name already, from the API's refusal (D-121). */
function takenBy(error: unknown, code: string): string | null {
  if (!isApiError(error) || error.code !== code) return null;
  return String(error.details[0]?.params.number ?? '');
}

/**
 * Sends what makes or renames a customer or a supplier. If one of that name is kept already, it asks whether
 * they are two, and only then keeps both; otherwise the form says what the API said.
 */
export function useSameName({ code, question }: SameNameOptions) {
  const confirm = useConfirm();
  return useCallback(
    async <Result>(
      send: (allow: { allow_same_name: boolean }, headers?: ActionHeaders) => Promise<Result>,
      headers?: ActionHeaders,
    ): Promise<Result> => {
      try {
        return await send({ allow_same_name: false }, headers);
      } catch (error) {
        const number = takenBy(error, code);
        if (number === null) throw error;
        const another = await confirm(question(number));
        if (!another) throw error;
        return send({ allow_same_name: true }, idempotencyHeaders(newIdempotencyKey()));
      }
    },
    [confirm, code, question],
  );
}
