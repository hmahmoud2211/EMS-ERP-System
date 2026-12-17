import { zodResolver } from '@hookform/resolvers/zod';
import type { TFunction } from 'i18next';
import { useMemo, useState } from 'react';
import { type DefaultValues, type FieldValues, type Path, useForm } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import type { z } from 'zod';

import { apiProblemMessage } from '@/api';

import { applyApiFieldErrors } from './applyApiFieldErrors';

export interface ApiFormOptions<Values extends FieldValues> {
  /** Builds the form's Zod schema with messages in the interface language. */
  schema: (t: TFunction) => z.ZodType<Values, Values>;
  defaultValues: DefaultValues<Values>;
  /**
   * An edited record's values once it loads. A later refresh, such as after a version conflict,
   * updates the fields the user hasn't touched and keeps what they typed.
   */
  values?: Values;
  /** The fields the API may name in its field errors (API_CONVENTIONS §7). */
  apiFields: readonly Path<Values>[];
}

/**
 * A form that sends to the API (Rule §14, DESIGN_SYSTEM §9): validated on blur, then on every
 * change. On submit, the API's field errors land on their fields and anything else shows above
 * the button as `formError`. `unsaved` says that something was entered and isn't sent yet.
 */
export function useApiForm<Values extends FieldValues>({
  schema,
  defaultValues,
  values,
  apiFields,
}: ApiFormOptions<Values>) {
  const { t } = useTranslation();
  const resolver = useMemo(() => zodResolver(schema(t)), [schema, t]);
  const form = useForm<Values>({
    resolver,
    defaultValues,
    values,
    resetOptions: { keepDirtyValues: true },
    mode: 'onBlur',
    reValidateMode: 'onChange',
  });
  const [formError, setFormError] = useState<string | null>(null);
  const [sent, setSent] = useState(false);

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
      setSent(false);
      try {
        await send(values);
        setSent(true);
      } catch (error) {
        if (handled?.(error)) return;
        if (!applyApiFieldErrors(error, form.setError, apiFields)) {
          setFormError(apiProblemMessage(error, t));
        }
      }
    });

  // `send` may go to another screen, so what is on its way counts as saved. It doesn't when `send`
  // found something wrong itself, and no longer once the form has the saved record's values.
  const { isDirty, isSubmitting, isSubmitSuccessful } = form.formState;
  const unsaved = isDirty && !isSubmitting && !(sent && isSubmitSuccessful);
  return { form, formError, submitWith, unsaved };
}
