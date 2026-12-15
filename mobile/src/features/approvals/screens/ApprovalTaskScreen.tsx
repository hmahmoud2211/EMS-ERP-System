import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionBar,
  ActionList,
  AppButton,
  QueryState,
  ScreenContainer,
} from '@/components';

import { ApprovalHistory } from '../components/ApprovalHistory';
import { ApprovalSubject } from '../components/ApprovalSubject';
import { ApprovalSummaryCard } from '../components/ApprovalSummaryCard';
import { DecisionSheet } from '../components/DecisionSheet';
import { HandOverSheet } from '../components/HandOverSheet';
import { useTaskScreen } from '../hooks/useTaskScreen';

/** A decision that waits for the user: what was asked, the discussion, and the choices. */
export function ApprovalTaskScreen() {
  const { t } = useTranslation();
  const { allowed, query, task, title, due, actions } = useTaskScreen();
  const heading = title ?? t('approvals.task');
  if (!allowed) return <AccessDeniedScreen title={heading} />;
  if (!task) {
    return (
      <ScreenContainer title={heading}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer
      scroll
      title={heading}
      footer={
        actions.pending && (
          <ActionBar>
            <AppButton
              label={t('approvals.actions.reject')}
              onPress={() => actions.decide('reject')}
              variant="destructive"
            />
            <AppButton
              label={t('approvals.actions.approve')}
              onPress={() => actions.decide('approve')}
            />
          </ActionBar>
        )
      }
    >
      <ApprovalSummaryCard
        approval={task.instance}
        due={due}
        onBehalfOf={task.on_behalf_of?.display_name}
      />
      <ApprovalSubject approval={task.instance} request={task.generic_request} />
      <ApprovalHistory actions={task.actions} />
      <ActionList title={t('actions.title')} items={actions.items} />
      <DecisionSheet {...actions.decision} />
      <HandOverSheet
        {...actions.handOver}
        title={t('approvals.handOver.title')}
        message={t('approvals.handOver.message')}
        confirmLabel={t('approvals.actions.delegate')}
      />
    </ScreenContainer>
  );
}
