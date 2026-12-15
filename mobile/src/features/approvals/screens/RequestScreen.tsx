import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  QueryState,
  ReasonSheet,
  ScreenContainer,
} from '@/components';

import { ApprovalProgress } from '../components/ApprovalProgress';
import { RequestSummaryCard } from '../components/RequestSummaryCard';
import { RequestValues } from '../components/RequestValues';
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
      <ReasonSheet
        {...actions.withdraw}
        title={t('approvals.withdraw.title')}
        message={t('approvals.withdraw.message')}
        label={t('approvals.fields.comment')}
        confirmLabel={t('approvals.actions.withdraw')}
        destructive
      />
    </ScreenContainer>
  );
}
