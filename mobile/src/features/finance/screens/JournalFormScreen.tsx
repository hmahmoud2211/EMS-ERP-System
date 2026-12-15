import { useTranslation } from 'react-i18next';

import { AppText, CodeAndNames, FormScreen, FormSelect } from '@/components';

import { useJournalFormScreen } from '../hooks/useJournalFormScreen';

/** A new journal, or one: the route says which (`/new` or `/[journalId]`). */
export function JournalFormScreen() {
  const { t } = useTranslation();
  const { screen, control, editing, isDefault, types } = useJournalFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} />
      <AppText tone="secondary">{t('finance.journals.codeHelper')}</AppText>
      <FormSelect
        control={control}
        name="journal_type"
        label={t('finance.journals.type')}
        options={types}
        disabled={editing}
        required
      />
      {isDefault && <AppText tone="secondary">{t('finance.journals.defaultHelper')}</AppText>}
    </FormScreen>
  );
}
