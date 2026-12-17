import { useTranslation } from 'react-i18next';

import { SentRecordList } from '@/features/approvals';

import type { TimesheetItem } from '../api/timesheetsApi';
import { useTimesheetListScreen } from '../hooks/useTimesheetListScreen';

/** One's own weeks so far, and the sheets of the employees one may see. */
export function TimesheetListScreen() {
  const { t } = useTranslation();
  return (
    <SentRecordList<TimesheetItem>
      {...useTimesheetListScreen()}
      title={t('timesheets.list.title')}
      empty={{ title: t('timesheets.list.empty'), icon: 'clipboard-text-clock-outline' }}
    />
  );
}
