import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { apiProblemMessage } from '@/api';
import { useToast } from '@/components';
import { useConfirm } from '@/hooks/useConfirm';
import { leaveWithoutAsking } from '@/hooks/useDiscardGuard';
import { goBack } from '@/navigation/goBack';
import { withRenamedFields } from '@/validation/renameApiFields';

import type { TimesheetEntry } from '../api/timesheetsApi';
import { entryField } from '../utils/entryValues';
import { withEntry } from '../utils/weeks';
import type { ShownWeek } from './useOwnWeek';
import { useSaveWeek } from './useSaveWeek';

function done() {
  leaveWithoutAsking();
  goBack();
}

/** Adds an entry to a week, changes the one that was opened, or removes it, then goes back. */
export function useStoreEntry(week: ShownWeek | null, opened: TimesheetEntry | null) {
  const { t } = useTranslation();
  const toast = useToast();
  const confirm = useConfirm();
  const saveWeek = useSaveWeek();
  const [saving, setSaving] = useState(false);

  const store = async (after: TimesheetEntry | null): Promise<void> => {
    if (!week) return;
    const entries = withEntry(week.entries, opened, after);
    if (!entries) {
      toast(t('timesheets.entries.gone'));
      return done();
    }
    setSaving(true);
    try {
      const index = after ? entries.indexOf(after) : -1;
      await withRenamedFields(saveWeek(week, entries), entryField(index));
      done();
    } finally {
      setSaving(false);
    }
  };
  const remove = async () => {
    const confirmed = await confirm({
      title: t('timesheets.entries.removeTitle'),
      message: t('timesheets.entries.removeMessage'),
      confirmLabel: t('timesheets.entries.remove'),
      destructive: true,
    });
    if (!confirmed) return;
    try {
      await store(null);
    } catch (error) {
      toast(apiProblemMessage(error, t));
    }
  };
  return { store, remove, saving };
}
