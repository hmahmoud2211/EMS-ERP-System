import { useTranslation } from 'react-i18next';

import { SentRecordList } from '@/features/approvals';

import { REQUEST_KINDS, type RequestKind } from '../constants/requestKinds';
import { useRequestList } from '../hooks/useRequestList';
import type { RequestItem } from '../hooks/useRequestText';

export interface RequestsListProps {
  kind: RequestKind;
}

/** Corrections or overtime: one's own, and everybody's for whoever may see them. */
export function RequestsList({ kind }: RequestsListProps) {
  const { t } = useTranslation();
  const list = useRequestList(kind);
  return (
    <SentRecordList<RequestItem>
      {...list}
      title={t(`attendance.${kind}.title`)}
      empty={{ title: t(`attendance.${kind}.empty`), icon: REQUEST_KINDS[kind].icon }}
    />
  );
}
