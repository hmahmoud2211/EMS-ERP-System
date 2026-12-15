import { useTranslation } from 'react-i18next';

import { FormDateField, FormRecordPicker, FormScreen, FormTextField } from '@/components';

import { EntryLines } from '../components/EntryLines';
import { useJournalEntryFormScreen } from '../hooks/useJournalEntryFormScreen';

/** A manual journal entry as a draft: the route says which, or a new one. */
export function JournalEntryFormScreen() {
  const { t } = useTranslation();
  const form = useJournalEntryFormScreen();
  const { screen, control, setValue } = form;
  return (
    <FormScreen {...screen}>
      <FormRecordPicker
        control={control}
        name="journal_id"
        label={t('finance.journals.one')}
        source={form.journals}
        valueLabel={form.journalLabel}
        required
      />
      <FormDateField
        control={control}
        name="entry_date"
        label={t('finance.entries.date')}
        required
      />
      <FormTextField
        control={control}
        name="description"
        label={t('finance.entries.description')}
        multiline
        required
      />
      <EntryLines
        control={control}
        setValue={setValue}
        base={form.base}
        currencies={form.currencies}
      />
    </FormScreen>
  );
}
