import { useTranslation } from 'react-i18next';

import { type ActionItem, ActionList } from '@/components';

import type { useSentRecord } from '../hooks/useSentRecord';
import { ApprovalProgress } from './ApprovalProgress';
import { WithdrawSheet } from './WithdrawSheet';

export interface SentRecordOutcomeProps extends ReturnType<typeof useSentRecord> {
  /** What else may be done with the record, under what the approval allows. */
  more?: readonly ActionItem[];
}

/** The end of a sent record's page: who decides, what happened, and what may still be done. */
export function SentRecordOutcome({
  approval,
  items,
  withdraw,
  more = [],
}: SentRecordOutcomeProps) {
  const { t } = useTranslation();
  return (
    <>
      <ApprovalProgress approval={approval} />
      <ActionList title={t('actions.title')} items={[...items, ...more]} />
      <WithdrawSheet {...withdraw} />
    </>
  );
}
