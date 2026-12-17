import { useLocalSearchParams } from 'expo-router';
import { useMemo, useState } from 'react';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import type { ActionItem, SelectOption } from '@/components';
import { useCostCenterSource } from '@/features/organizations';
import { useDayTitle } from '@/hooks/useDayTitle';
import { useToday } from '@/hooks/useToday';
import { useFormatters, useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';
import { useApiForm } from '@/validation/useApiForm';

import type { TimesheetEntry } from '../api/timesheetsApi';
import { createEntrySchema, ENTRY_API_NAMES } from '../schemas/timesheetSchemas';
import { minutesLeft, toEntry, toEntryValues } from '../utils/entryValues';
import { daysOf, withEntry } from '../utils/weeks';
import { useActivityOptions } from './useActivityOptions';
import { useOwnWeek } from './useOwnWeek';
import { useStoreEntry } from './useStoreEntry';

type Params = { day: string; position?: string; date?: string };

/** Some time of one's own week: new, or an entry of it to change or remove (D-109). */
export function useEntryFormScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const dayTitle = useDayTitle();
  const today = useToday();
  const { can, moduleOn } = usePermissions();
  const { day = '', position, date = today } = useLocalSearchParams<Params>();
  const allowed = moduleOn('timesheets');
  const { week, query } = useOwnWeek(day, allowed);
  // The entry as it was opened: the week may change under the form.
  const [opened, setOpened] = useState<{ entry: TimesheetEntry | null } | null>(null);
  if (week && !opened) setOpened({ entry: week.entries[Number(position ?? 0) - 1] ?? null });
  const entry = opened?.entry ?? null;
  const { store, remove, saving } = useStoreEntry(week, entry);
  const activities = useActivityOptions(entry?.activity_code ?? null, allowed);

  const days = useMemo(
    () =>
      daysOf(week?.startsOn ?? today, [])
        .filter((each) => each.date <= today)
        .map((each): SelectOption => ({ value: each.date, label: dayTitle(each.date) })),
    [week?.startsOn, today, dayTitle],
  );
  const firstDay = (days.find(({ value }) => value === date) ?? days.at(-1))?.value ?? null;
  const values = useMemo(
    () => (opened ? toEntryValues(opened.entry, firstDay, name) : undefined),
    [opened, firstDay, name],
  );
  const { form, formError, submitWith, unsaved } = useApiForm({
    schema: createEntrySchema,
    defaultValues: toEntryValues(null, null, name),
    values,
    apiFields: ENTRY_API_NAMES,
  });
  const save = submitWith(async (input) => {
    const activity = activities.find(input.activity_code_id);
    if (!week || !activity) return;
    const after = toEntry(input, activity);
    const others = withEntry(week.entries, entry, null) ?? week.entries;
    const left = minutesLeft(others, after.work_date);
    if (after.minutes > left) {
      const message = t('timesheets.entries.dayFull', { duration: format.duration(left) });
      return form.setError('hours', { message });
    }
    await store(after);
  });

  const isEditing = position !== undefined;
  const problem =
    isEditing && opened && !entry
      ? 'timesheets.entries.gone'
      : week && !week.canChange
        ? 'timesheets.entries.closed'
        : activities.query.data && activities.options.length === 0
          ? 'timesheets.entries.noActivities'
          : null;
  const removal: ActionItem = {
    key: 'remove',
    label: t('timesheets.entries.remove'),
    icon: 'delete-outline',
    destructive: true,
    onPress: () => void remove(),
  };
  return {
    screen: {
      title: t(isEditing ? 'timesheets.entries.edit' : 'timesheets.entries.new'),
      allowed,
      loading: !week ? query : activities.query.data ? null : activities.query,
      readOnly: problem !== null,
      onSave: () => void save(),
      saving,
      unsaved,
      formError,
      actions: isEditing && problem === null ? [removal] : [],
    },
    control: form.control,
    setValue: form.setValue,
    /** Why it can't be changed now. */
    problem: problem && t(problem),
    days,
    activities: activities.options,
    /** To charge it to another cost center than their own department's: for whoever sees them. */
    costCenters: useCostCenterSource(),
    canCharge: can('organizations.view'),
    costCenterName: useWatch({ control: form.control, name: 'cost_center_name' }),
  };
}
