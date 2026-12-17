import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  QueryState,
  ReasonSheet,
  ScreenContainer,
} from '@/components';

import { ActivityCard } from '../components/ActivityCard';
import { LinkedRecords } from '../components/LinkedRecords';
import { useActivityScreen } from '../hooks/useActivityScreen';

/** A call, a meeting, a visit, or a follow-up: what it is about, and what came of it. */
export function ActivityScreen() {
  const { t } = useTranslation();
  const { allowed, query, activity, actions, complete } = useActivityScreen();
  const title = activity?.subject ?? t('crm.activities.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!activity) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  const { customer, opportunity, lead } = activity;
  return (
    <ScreenContainer scroll title={title} named>
      <ActivityCard activity={activity} />
      <LinkedRecords customer={customer} opportunity={opportunity} lead={lead} />
      <ActionList title={t('actions.title')} items={actions} />
      <ReasonSheet
        {...complete}
        title={t('crm.activities.completeTitle')}
        message={t('crm.activities.completeMessage')}
        label={t('crm.activities.fields.result')}
        maxLength={4000}
        confirmLabel={t('crm.activities.actions.complete')}
      />
    </ScreenContainer>
  );
}
