import { Fragment } from 'react';
import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionBar,
  ActionList,
  AppButton,
  AppCard,
  AppText,
  DetailRow,
  EmptyState,
  LifecycleBadge,
  ListGroup,
  ListItem,
  QueryState,
  ScreenContainer,
} from '@/components';

import { useWorkflowVersionScreen } from '../hooks/useWorkflowVersionScreen';

/** One version of a workflow: its stages in order, and who decides each step. */
export function WorkflowVersionScreen() {
  const { t } = useTranslation();
  const { title, allowed, query, version, add, actions } = useWorkflowVersionScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!version) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  const footer = add && (
    <ActionBar>
      <AppButton label={add.label} icon="plus" onPress={add.onPress} />
    </ActionBar>
  );
  return (
    <ScreenContainer scroll title={title} footer={footer}>
      <AppCard>
        <DetailRow label={t('workflows.one')} value={version.workflow} />
        <DetailRow label={t('records.fields.status')}>
          <LifecycleBadge status={version.status} />
        </DetailRow>
      </AppCard>
      {version.stages.length === 0 && (
        <EmptyState title={t('workflows.steps.empty')} icon="sitemap-outline" />
      )}
      {version.stages.map((stage) => (
        <Fragment key={stage.key}>
          <ListGroup title={stage.title}>
            {stage.steps.map(({ key, ...step }) => (
              <ListItem key={key} {...step} />
            ))}
          </ListGroup>
          {stage.mode && <AppText tone="secondary">{stage.mode}</AppText>}
        </Fragment>
      ))}
      <ActionList title={t('actions.title')} items={actions} />
    </ScreenContainer>
  );
}
