import { zodResolver } from '@hookform/resolvers/zod';
import type { TFunction } from 'i18next';
import { useMemo, useState } from 'react';
import { type DefaultValues, type FieldValues, type Path, useForm } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import type { z } from 'zod';

import { apiErrorMessage } from '@/api';

import { applyApiFieldErrors } from './applyApiFieldErrors';

export interface ApiFormOptions<Values extends FieldValues> {
  /** Builds the form's Zod schema with messages in the interface language. */
  schema: (t: TFunction) => z.ZodType<Values, Values>;
  defaultValues: DefaultValues<Values>;
  /** The fields the API may name in its field errors (API_CONVENTIONS §7). */
  apiFields: readonly Path<Values>[];
}

/**
 * A form that sends to the API (Rule §14, DESIGN_SYSTEM §9): validated on blur, then on every
 * change. On submit, the API's field errors land on their fields and anything else shows above
 * the button as `formError`.
 */
export function useApiForm<Values extends FieldValues>({
  schema,
  defaultValues,
  apiFields,
}: ApiFormOptions<Values>) {
  const { t } = useTranslation();
  const resolver = useMemo(() => zodResolver(schema(t)), [schema, t]);
  const form = useForm<Values>({
    resolver,
    defaultValues,
    mode: 'onBlur',
    reValidateMode: 'onChange',
  });
  const [formError, setFormError] = useState<string | null>(null);

  /**
   * Submits through `send`. `handled` may take an error first, such as an expired link that
   * changes the whole screen; it returns true when it did.
   */
  const submitWith = (
    send: (values: Values) => Promise<void>,
    handled?: (error: unknown) => boolean,
  ) =>
    form.handleSubmit(async (values) => {
      setFormError(null);
      try {
        await send(values);
      } catch (error) {
        if (handled?.(error)) return;
        if (!applyApiFieldErrors(error, form.setError, apiFields)) {
          setFormError(apiErrorMessage(error, t));
        }
      }
    });

  return { form, formError, submitWith };
}
