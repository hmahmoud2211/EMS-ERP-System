import { type ActionHeaders } from '@/hooks/useActionKey';
import { useRecordForm } from '@/hooks/useRecordForm';
import { orNull } from '@/validation/fields';

import { CRM_LISTS, type EntryRead } from '../api/setUpApi';
import { CRM_LIST_TEXTS } from '../constants/crmLinks';
import { createEntrySchema, type EntryValues } from '../schemas/pipelineSchemas';
import { useCrmListParam } from './useCrmListScreen';
import { SET_UP } from './useCrmQueries';
import { crmLists } from './useSetUpQueries';

const EMPTY: EntryValues = { name_en: '', name_ar: '', active: true };

const toValues = (entry: EntryRead): EntryValues => ({
  name_en: entry.name_en ?? '',
  name_ar: entry.name_ar ?? '',
  active: entry.active,
});
const toBody = ({ name_en: english, name_ar: arabic, active }: EntryValues) => ({
  names: { name_en: orNull(english), name_ar: orNull(arabic) },
  active,
});
type EntryBody = ReturnType<typeof toBody>;

/** A new entry of one of the short lists, or one's names and whether it is still offered. */
export function useCrmListEntryFormScreen() {
  const list = useCrmListParam();
  const texts = CRM_LIST_TEXTS[list];
  const api = CRM_LISTS[list];
  const { form, editing, screen } = useRecordForm({
    param: 'entryId',
    permissions: { create: SET_UP, update: SET_UP },
    useRecord: crmLists[list].useOne,
    send: {
      create: ({ names }: EntryBody, headers?: ActionHeaders) => api.create(names, headers),
      update: (id, { names, active, version }: EntryBody & { version: number }) =>
        api.update(id, { ...names, active, version }),
    },
    refresh: [crmLists[list].keys.all],
    schema: createEntrySchema,
    empty: EMPTY,
    toValues,
    toBody,
    apiFields: ['name_en', 'name_ar'],
    titles: {
      create: texts.add,
      update: texts.edit,
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  return { screen, control: form.control, editing };
}
