import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  FormAnswers,
  QueryState,
  ScreenContainer,
} from '@/components';
import { OwnOrderCard } from '@/features/employee-services';

import { ApprovalProgress } from '../components/ApprovalProgress';
import { RequestSummaryCard } from '../components/RequestSummaryCard';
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
      <OwnOrderCard requestId={request.id} approved={request.status === 'approved'} />
      <FormAnswers filled={request} />
      <ApprovalProgress approval={approval} />
      <ActionList title={t('actions.title')} items={actions.items} />
      <WithdrawSheet {...actions.withdraw} />
    </ScreenContainer>
  );
}
