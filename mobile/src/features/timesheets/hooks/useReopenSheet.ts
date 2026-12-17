import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { type ActionItem, useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { AFTER_APPROVAL_ACTION } from '@/features/approvals';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { goBack } from '@/navigation/goBack';

import { type TimesheetRead, timesheetsApi } from '../api/timesheetsApi';
import { MAX_REASON } from '../schemas/timesheetSchemas';
import { board, timesheets } from './useTimesheetQueries';

interface Reopening {
  id: string;
  version: number;
  reason: string | null;
}

/** Opening an approved sheet of somebody else's again (D-109), which needs a reason. It is their
 * draft then, which nobody else sees, so the screen that showed it closes. */
export function useReopenSheet(sheet: TimesheetRead | undefined) {
  const { t } = useTranslation();
  const toast = useToast();
  const [visible, setVisible] = useState(false);
  const reopen = useStepUpMutation(
    ({ id, ...body }: Reopening, headers) => timesheetsApi.act(id, 'reopen', body, headers),
    // Not the sheet itself: there is nothing more to read.
    [timesheets.keys.lists(), board.keys.all, ...AFTER_APPROVAL_ACTION],
  );
  const item: ActionItem = {
    key: 'reopen',
    label: t('timesheets.reopen.action'),
    icon: 'lock-open-outline',
    onPress: () => setVisible(true),
  };
  return {
    item,
    reason: {
      visible,
      onClose: () => setVisible(false),
      title: t('timesheets.reopen.title'),
      message: t('timesheets.reopen.message'),
      label: t('timesheets.fields.reason'),
      required: true,
      maxLength: MAX_REASON,
      confirmLabel: t('timesheets.reopen.action'),
      onSubmit: async (reason: string | null) => {
        if (!sheet) return;
        await reopen.mutateAsync({ id: sheet.id, version: sheet.version, reason });
        setVisible(false);
        toast(t('timesheets.reopen.done'));
        goBack(ROUTES.timesheetBoard);
      },
    },
  };
}
