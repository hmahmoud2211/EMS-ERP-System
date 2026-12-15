import { useTranslation } from 'react-i18next';

import { QueryState, ScreenContainer } from '@/components';

import { ApprovalHistory } from '../components/ApprovalHistory';
import { ApprovalSteps } from '../components/ApprovalSteps';
import { ApprovalSummaryCard } from '../components/ApprovalSummaryCard';
import { RequestValues } from '../components/RequestValues';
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
      {approval.generic_request && <RequestValues request={approval.generic_request} />}
      <ApprovalSteps tasks={approval.tasks} />
      <ApprovalHistory actions={approval.actions} />
    </ScreenContainer>
  );
}
