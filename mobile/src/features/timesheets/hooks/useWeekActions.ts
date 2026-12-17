import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { SheetChoice } from '@/components';
import { useRequestTypeChoice, useSentRecord } from '@/features/approvals';
import { useRecordAction } from '@/hooks/useRecordAction';
import { useToday } from '@/hooks/useToday';
import { usePermissions } from '@/permissions';

import { timesheetsApi } from '../api/timesheetsApi';
import { totalMinutes } from '../utils/weeks';
import type { ShownWeek } from './useOwnWeek';
import { AFTER_SHEET_CHANGE, TIMESHEET } from './useTimesheetQueries';

interface Sending {
  id: string;
  version: number;
  request_type_id: string | null;
}

/**
 * Sending one's own week for approval, and what may still be done with it then (D-109). It is sent
 * as the API has it, so not while entries are only on this device.
 */
export function useWeekActions(week: ShownWeek | null) {
  const { t } = useTranslation();
  const today = useToday();
  const { moduleOn } = usePermissions();
  const [choosing, setChoosing] = useState(false);
  const { run, sending } = useRecordAction(
    ({ id, ...body }: Sending, headers) => timesheetsApi.act(id, 'submit', body, headers),
    AFTER_SHEET_CHANGE,
  );
  const sheet = week?.sheet ?? null;
  const canSend =
    week !== null &&
    sheet !== null &&
    week.canChange &&
    !week.kept &&
    totalMinutes(week.entries) > 0 &&
    // Without approvals there is nobody to send it to.
    moduleOn('approvals');
  // A returned one keeps its request type.
  const { options, isLoading } = useRequestTypeChoice(
    TIMESHEET,
    canSend && sheet.status !== 'returned',
  );
  const outcome = useSentRecord({
    record: sheet ?? undefined,
    withdraw: ({ id, ...body }, headers) => timesheetsApi.act(id, 'withdraw', body, headers),
    refresh: AFTER_SHEET_CHANGE,
  });

  const submit = async (requestTypeId: string | null) => {
    setChoosing(false);
    if (!week || !sheet) return;
    await run({
      send: { id: sheet.id, version: sheet.version, request_type_id: requestTypeId },
      confirm:
        today < week.endsOn
          ? {
              title: t('timesheets.send.earlyTitle'),
              message: t('timesheets.send.earlyMessage'),
              confirmLabel: t('approvals.records.send'),
            }
          : undefined,
      done: t('approvals.records.sent'),
    });
  };
  return {
    outcome,
    send: canSend
      ? {
          onPress: () => (options.length > 0 ? setChoosing(true) : void submit(null)),
          sending: sending || isLoading,
        }
      : null,
    types: {
      visible: choosing,
      onClose: () => setChoosing(false),
      title: t('approvals.records.type'),
      choices: options.map(({ value, label }): SheetChoice<string> => ({
        key: value,
        title: label,
      })),
      onChoose: (id: string) => void submit(id),
    },
  };
}
