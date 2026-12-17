import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow, LifecycleBadge, ScreenContainer } from '@/components';
import { SentRecordOutcome } from '@/features/approvals';
import { useFormatters } from '@/localization';

import type { CorrectionRead, OvertimeRead } from '../api/requestsApi';
import type { RequestKind } from '../constants/requestKinds';
import { useRequestActions } from '../hooks/useRequestActions';
import { useRequestText } from '../hooks/useRequestText';

export interface RequestDetailProps {
  kind: RequestKind;
  request: CorrectionRead | OvertimeRead;
  /** The day it is about: what it has now, and what it had. */
  children: ReactNode;
}

/** A correction or overtime: what is asked and why, the day, who decides, and what happened. */
export function RequestDetail({ kind, request, children }: RequestDetailProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useRequestText();
  const outcome = useRequestActions(kind, request);
  const entered = text.entered(request);
  return (
    <ScreenContainer scroll title={request.number ?? t('attendance.entries.one')}>
      <AppCard>
        <LifecycleBadge status={request.status} />
        <DetailRow label={t('attendance.fields.employee')} value={text.employee(request)} />
        <DetailRow label={t('attendance.fields.day')} value={text.date(request)} />
        <DetailRow label={t(`attendance.${kind}.asked`)} value={text.asked(request)} />
        <DetailRow label={t('attendance.requests.reason')} value={request.reason} />
        <DetailRow
          label={t(entered ? 'attendance.entries.enteredAt' : 'approvals.records.askedAt')}
          value={format.dateTime(request.created_at)}
        />
      </AppCard>
      {children}
      <SentRecordOutcome {...outcome} />
    </ScreenContainer>
  );
}
