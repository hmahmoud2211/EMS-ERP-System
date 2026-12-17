import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, ActionList, QueryState, ScreenContainer } from '@/components';

import { ApprovalProgress } from '../components/ApprovalProgress';
import { RequestSummaryCard } from '../components/RequestSummaryCard';
import { RequestValues } from '../components/RequestValues';
import { WithdrawSheet } from '../components/WithdrawSheet';
import { useRequestScreen } from '../hooks/useRequestScreen';

/** One of the user's own requests: what they asked for, who decides, and what happened. */
export function RequestScreen() {
  const { t } = useTranslation();
  const { allowed, query, request, approval, title, actions } = useRequestScreen();
  const heading = title ?? t('approvals.request');
  if (!allowed) return <AccessDeniedScreen title={heading} />;
  if (!request) {
    return (
      <ScreenContainer title={heading}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={heading}>
      <RequestSummaryCard request={request} />
      <RequestValues request={request} />
      <ApprovalProgress approval={approval} />
      <ActionList title={t('actions.title')} items={actions.items} />
      <WithdrawSheet {...actions.withdraw} />
    </ScreenContainer>
  );
}
