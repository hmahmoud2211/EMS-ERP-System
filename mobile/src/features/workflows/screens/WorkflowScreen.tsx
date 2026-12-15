import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  AppCard,
  DetailRow,
  QueryState,
  RecordStatusRow,
  ScreenContainer,
  VersionList,
} from '@/components';

import { useWorkflowScreen } from '../hooks/useWorkflowScreen';

/** One approval workflow, with its versions: the published one decides new requests. */
export function WorkflowScreen() {
  const { t } = useTranslation();
  const { title, allowed, query, workflow, versions, actions } = useWorkflowScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!workflow) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      <AppCard>
        <DetailRow label={t('records.fields.code')} value={workflow.code} ltr />
        <DetailRow label={t('workflows.fields.kind')} value={workflow.kind} />
        <DetailRow label={t('workflows.fields.cancellable')} value={workflow.cancellable} />
        <RecordStatusRow inactive={workflow.inactive} />
      </AppCard>
      <VersionList versions={versions} />
      <ActionList title={t('actions.title')} items={actions} />
    </ScreenContainer>
  );
}
