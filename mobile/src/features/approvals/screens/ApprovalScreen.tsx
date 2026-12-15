import { useTranslation } from 'react-i18next';

import { QueryState, ScreenContainer } from '@/components';

import { ApprovalProgress } from '../components/ApprovalProgress';
import { ApprovalSubject } from '../components/ApprovalSubject';
import { ApprovalSummaryCard } from '../components/ApprovalSummaryCard';
import { useApprovalScreen } from '../hooks/useApprovalScreen';

/** One approval to read: what was asked, its steps, and its history. Deciding is in the inbox. */
export function ApprovalScreen() {
  const { t } = useTranslation();
  const { query, approval, title } = useApprovalScreen();
  const heading = title ?? t('approvals.approval');
  if (!approval) {
    return (
      <ScreenContainer title={heading}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={heading}>
      <ApprovalSummaryCard approval={approval} />
      <ApprovalSubject approval={approval} request={approval.generic_request} />
      <ApprovalProgress approval={approval} />
    </ScreenContainer>
  );
}
