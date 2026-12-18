import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, ActionList, QueryState, ScreenContainer } from '@/components';
import { RecordDocuments } from '@/features/documents';

import { LinkedRecords } from '../components/LinkedRecords';
import { OpportunityCard } from '../components/OpportunityCard';
import { RecordActivities } from '../components/RecordActivities';
import { StageHistory } from '../components/StageHistory';
import { CRM_RECORD_TYPES } from '../constants/recordTypes';
import { useOpportunityScreen } from '../hooks/useOpportunityScreen';

/** An opportunity: where it stands, its documents, what was said and planned, and how it got there. */
export function OpportunityScreen() {
  const { t } = useTranslation();
  const { allowed, query, opportunity, actions } = useOpportunityScreen();
  const title = opportunity?.title ?? t('crm.opportunities.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!opportunity) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title} named>
      <OpportunityCard opportunity={opportunity} />
      <ActionList title={t('actions.title')} items={actions} />
      <LinkedRecords customer={opportunity.customer} lead={opportunity.lead} />
      <RecordDocuments
        record={{
          type: CRM_RECORD_TYPES.opportunity,
          id: opportunity.id,
          canChange: opportunity.can_update,
        }}
      />
      <RecordActivities record={{ opportunityId: opportunity.id }} />
      <StageHistory opportunityId={opportunity.id} />
    </ScreenContainer>
  );
}
