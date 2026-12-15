import { router } from 'expo-router';
import { useCallback, useMemo } from 'react';

import { ROUTES } from '@/config/routes';
import { useCurrencyOptions } from '@/features/settings';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useRecordOption } from '@/hooks/useRecordOption';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';
import { toCalendarDate } from '@/utils/calendarDate';
import { renameApiFields } from '@/validation/renameApiFields';

import { entriesApi, type EntryRead } from '../api/entriesApi';
import { createEntrySchema, ENTRY_API_NAMES, entryField } from '../schemas/entrySchema';
import { toEntryBody, toEntryValues } from '../utils/entryValues';
import { entries, journals, useFinanceSettingsQuery } from './useFinanceQueries';

const CREATE = 'finance.journal_entries.create';
type Body = ReturnType<typeof toEntryBody>;

async function renamed<Result>(request: Promise<Result>): Promise<Result> {
  try {
    return await request;
  } catch (error) {
    throw renameApiFields(error, entryField);
  }
}
const send = {
  create: (body: Body, headers?: Record<string, string>) =>
    renamed(entriesApi.create(body, headers)),
  update: (id: string, body: Body & { version: number }) => renamed(entriesApi.update(id, body)),
};

/** A draft entry, new or not. Saving it posts nothing: that is done from the entry itself, and
 * usually by somebody else. */
export function useJournalEntryFormScreen() {
  const name = useLocalizedName();
  const toOption = useRecordOption();
  const { can } = usePermissions();
  const form = useRecordForm({
    param: 'entryId',
    permissions: { create: CREATE, update: CREATE },
    useRecord: entries.useOne,
    send,
    refresh: [entries.keys.all],
    schema: createEntrySchema,
    empty: {
      journal_id: null,
      entry_date: toCalendarDate(new Date()),
      description: '',
      lines: [],
    },
    toValues: useCallback((entry: EntryRead) => toEntryValues(entry, name), [name]),
    toBody: toEntryBody,
    apiFields: ENTRY_API_NAMES,
    titles: {
      create: 'finance.entries.new',
      update: 'finance.entries.edit',
      created: 'finance.entries.saved',
      saved: 'records.done.saved',
    },
    onSaved: ({ id }, created) => {
      if (created) router.replace({ pathname: ROUTES.journalEntry, params: { entryId: id } });
      else if (router.canGoBack()) router.back();
    },
  });
  const { allowed } = form.screen;
  const settings = useFinanceSettingsQuery(allowed && can('finance.view'));
  const base = settings.data?.base_currency_code ?? '';
  const others = useCurrencyOptions(allowed) ?? [];
  const journal = form.record?.journal;
  return {
    screen: form.screen,
    control: form.form.control,
    setValue: form.form.setValue,
    journals: useMemo(() => journals.source(toOption, { status: 'active' }), [toOption]),
    journalLabel: journal ? name(journal.name_en, journal.name_ar) : null,
    base,
    // The base currency first: most lines are in it.
    currencies: [base, ...others.map(({ value }) => value).filter((code) => code !== base)].filter(
      Boolean,
    ),
  };
}
