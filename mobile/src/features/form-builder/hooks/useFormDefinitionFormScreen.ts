import { router } from 'expo-router';

import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { orNull } from '@/validation/fields';

import { type FormRead, formsApi } from '../api/formsApi';
import {
  createFormDefinitionSchema,
  type FormDefinitionValues,
} from '../schemas/formDefinitionSchema';
import { forms } from './useFormQueries';

const MANAGE = 'approvals.forms.manage';
const EMPTY: FormDefinitionValues = { code: '', name_en: '', name_ar: '', active: true };

const toValues = (form: FormRead): FormDefinitionValues => ({
  code: form.code,
  name_en: form.name_en ?? '',
  name_ar: form.name_ar ?? '',
  active: form.active,
});

const toBody = (values: FormDefinitionValues) => ({
  ...values,
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
});
type Body = ReturnType<typeof toBody>;

// A form keeps its code, and starts active.
const send = {
  create: ({ active: _active, ...body }: Body, headers?: Record<string, string>) =>
    formsApi.create(body, headers),
  update: (id: string, { code: _code, ...body }: Body & { version: number }) =>
    formsApi.update(id, body),
};

/** A new form, which then opens to get its fields, or one's names. */
export function useFormDefinitionFormScreen() {
  const form = useRecordForm({
    param: 'formId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: forms.useOne,
    send,
    refresh: [forms.keys.all],
    schema: createFormDefinitionSchema,
    empty: EMPTY,
    toValues,
    toBody,
    apiFields: Object.keys(EMPTY) as (keyof FormDefinitionValues)[],
    titles: {
      create: 'formBuilder.new',
      update: 'formBuilder.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: (saved, created) => {
      if (created) router.replace({ pathname: ROUTES.form, params: { formId: saved.id } });
      else if (router.canGoBack()) router.back();
    },
  });
  return { screen: form.screen, control: form.form.control, editing: form.editing };
}
