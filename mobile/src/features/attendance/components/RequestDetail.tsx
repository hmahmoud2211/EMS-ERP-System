import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

import {
  ActionList,
  AppCard,
  DetailRow,
  LifecycleBadge,
  ReasonSheet,
  ScreenContainer,
} from '@/components';
import { ApprovalProgress } from '@/features/approvals';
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
  const { approval, items, withdraw } = useRequestActions(kind, request);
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
          label={t(entered ? 'attendance.entries.enteredAt' : 'attendance.requests.askedAt')}
          value={format.dateTime(request.created_at)}
        />
      </AppCard>
      {children}
      <ApprovalProgress approval={approval} />
      <ActionList title={t('actions.title')} items={items} />
      <ReasonSheet
        {...withdraw}
        title={t('approvals.withdraw.title')}
        message={t('approvals.withdraw.message')}
        label={t('approvals.fields.comment')}
        confirmLabel={t('approvals.actions.withdraw')}
        destructive
      />
    </ScreenContainer>
  );
}
