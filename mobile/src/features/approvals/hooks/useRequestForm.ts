import { router } from 'expo-router';
import type { TFunction } from 'i18next';
import { useCallback, useMemo, useState } from 'react';
import type { Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import {
  dynamicApiFields,
  dynamicFormSchema,
  type DynamicFormValues,
  initialValues,
  toRequestValues,
  useToast,
} from '@/components';
import { ROUTES } from '@/config/routes';
import { useEmployeeSource } from '@/features/employees';
import { useDepartmentSource } from '@/features/organizations';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useLocalizedName } from '@/localization';
import { useApiForm } from '@/validation/useApiForm';

import { type RequestRead, requestsApi } from '../api/approvalsApi';
import { AFTER_APPROVAL_ACTION } from './useApprovalQueries';
import type { RequestDraft } from './useRequestFormScreen';

/** Back to the request's page, which was open when editing; a new one takes the form's place. */
function leave(requestId: string, editing: boolean) {
  if (editing && router.canGoBack()) router.back();
  else router.replace({ pathname: ROUTES.request, params: { requestId } });
}

/**
 * A request's form (D-090): saved as a draft with fields still empty, or submitted once it is
 * complete. Saving comes first either way, so a submission the API refuses leaves the draft, and
 * trying again changes that one instead of making another.
 */
export function useRequestForm(draft: RequestDraft) {
  const { t } = useTranslation();
  const toast = useToast();
  const name = useLocalizedName();
  const { definition } = draft;
  const [saved, setSaved] = useState(draft.saved);
  const create = useStepUpMutation(requestsApi.create, AFTER_APPROVAL_ACTION);
  const update = useStepUpMutation(
    (body: { id: string; version: number; values: RequestRead['values'] }) =>
      requestsApi.update(body.id, { version: body.version, values: body.values }),
    AFTER_APPROVAL_ACTION,
  );
  const send = useStepUpMutation(
    ({ id, version }: { id: string; version: number }, headers) =>
      requestsApi.act(id, 'submit', { version }, headers),
    AFTER_APPROVAL_ACTION,
  );
  const schema = useCallback(
    (translate: TFunction) => dynamicFormSchema(translate, definition, { complete: false }),
    [definition],
  );
  const [defaultValues] = useState(() => ({ values: initialValues(definition, draft.stored) }));
  const { form, formError, submitWith } = useApiForm<DynamicFormValues>({
    schema,
    defaultValues,
    apiFields: useMemo(() => dynamicApiFields(definition), [definition]),
  });
  const store = async (input: DynamicFormValues) => {
    const values = toRequestValues(definition, input.values) as RequestRead['values'];
    const record = saved
      ? await update.mutateAsync({ ...saved, values })
      : await create.mutateAsync({ request_type_id: draft.requestTypeId, values });
    setSaved({ id: record.id, version: record.version });
    return record;
  };
  /** Marks what a submission still needs; a draft doesn't. */
  const complete = (input: DynamicFormValues) => {
    const result = dynamicFormSchema(t, definition, { complete: true }).safeParse(input);
    (result.error?.issues ?? []).forEach(({ path, message }, index) =>
      form.setError(
        path.join('.') as Path<DynamicFormValues>,
        { type: 'required', message },
        { shouldFocus: index === 0 },
      ),
    );
    return result.success;
  };
  const save = submitWith(async (input) => {
    const record = await store(input);
    toast(t('approvals.done.saved'));
    leave(record.id, draft.saved !== null);
  }, isStepUpCancelled);
  const submit = submitWith(async (input) => {
    if (!complete(input)) return;
    const { id, version } = await store(input);
    await send.mutateAsync({ id, version });
    toast(t('approvals.done.submit'));
    leave(id, draft.saved !== null);
  }, isStepUpCancelled);
  const labels = useMemo(
    () =>
      Object.fromEntries(
        Object.entries(draft.stored).flatMap(([key, value]) => {
          const named = typeof value === 'string' ? draft.names[value] : undefined;
          return named ? [[key, name(named.name_en, named.name_ar)]] : [];
        }),
      ),
    [draft, name],
  );
  return {
    control: form.control,
    sources: { employee: useEmployeeSource(), department: useDepartmentSource() },
    valueLabels: labels,
    formError,
    save: () => void save(),
    submit: () => void submit(),
    busy: form.formState.isSubmitting,
  };
}
