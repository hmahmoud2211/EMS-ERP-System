import { router } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { FIELD_TYPES, useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useLocalizedName } from '@/localization';
import { renameApiFields } from '@/validation/renameApiFields';
import { useApiForm } from '@/validation/useApiForm';

import {
  createFieldSchema,
  EMPTY_FIELD,
  EMPTY_OPTION,
  type FieldValues,
} from '../schemas/fieldSchema';
import { toFieldValues } from '../utils/fieldValues';
import { FIELD_API_NAMES, fieldErrorName, withFieldValues } from '../utils/fieldChange';
import { fieldsOf, moveField, removeField } from '../utils/sections';
import { useFieldActions } from './useFieldActions';
import { useFieldFacts } from './useFieldFacts';
import { useFormDraft } from './useFormDraft';

/** A draft's field, new or not. A new one goes last in the route's section, or starts a section
 * of its own; its type is chosen then, and stays. */
export function useFieldFormScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const name = useLocalizedName();
  const draft = useFormDraft();
  const { params, sections } = draft;
  const { fieldKey = '', section: into = '' } = params;
  const fields = useMemo(() => fieldsOf(sections), [sections]);
  const field = fields.find((each) => each.key === fieldKey);
  const earlier = useMemo(
    () => (field ? fields.slice(0, fields.indexOf(field)) : fields),
    [fields, field],
  );
  const facts = useFieldFacts(earlier);
  const ready = draft.query.data !== undefined && facts !== undefined;
  const replace = useStepUpMutation(draft.replace, draft.refresh);
  const { form, formError, submitWith, unsaved } = useApiForm<FieldValues>({
    schema: useMemo(() => createFieldSchema(facts ?? []), [facts]),
    defaultValues: { ...EMPTY_FIELD, options: [EMPTY_OPTION] },
    values: useMemo(
      () => (field && facts ? toFieldValues(field, facts) : undefined),
      [field, facts],
    ),
    apiFields: FIELD_API_NAMES,
  });

  const submit = submitWith(async (values) => {
    const { key, next } = withFieldValues(sections, values, { field, into, facts: facts ?? [] });
    try {
      await replace.mutateAsync(next);
    } catch (error) {
      throw renameApiFields(error, fieldErrorName(next, key));
    }
    toast(t('records.done.saved'));
    if (router.canGoBack()) router.back();
  }, isStepUpCancelled);

  const actions = useFieldActions(
    draft,
    field && {
      earlier: moveField(sections, field.key, 'earlier'),
      later: moveField(sections, field.key, 'later'),
      removed: removeField(sections, field.key),
      confirm: {
        title: t('formBuilder.removeFieldTitle', { name: name(field.label_en, field.label_ar) }),
        message: t('formBuilder.removeFieldMessage'),
        label: t('formBuilder.removeField'),
      },
    },
  );
  return {
    control: form.control,
    facts: facts ?? [],
    isNew: !fieldKey,
    startsSection: !fieldKey && !into,
    types: FIELD_TYPES.map((value) => ({ value, label: t(`formBuilder.types.${value}`) })),
    screen: {
      title: t(fieldKey ? 'formBuilder.editField' : 'formBuilder.newField'),
      allowed: draft.allowed,
      loading: ready ? null : draft.query,
      onSave: () => void submit(),
      saving: replace.isPending,
      unsaved,
      formError,
      actions,
    },
  };
}
