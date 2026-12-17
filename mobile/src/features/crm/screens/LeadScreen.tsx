import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  QueryState,
  ReasonSheet,
  ScreenContainer,
} from '@/components';

import { LeadCard } from '../components/LeadCard';
import { LinkedRecords } from '../components/LinkedRecords';
import { RecordActivities } from '../components/RecordActivities';
import { useLeadScreen } from '../hooks/useLeadScreen';

/** A lead: what is needed, by whom, what was said about it, and what may be done with it. */
export function LeadScreen() {
  const { t } = useTranslation();
  const { allowed, query, lead, actions, disqualify } = useLeadScreen();
  const title = lead?.subject ?? t('crm.leads.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!lead) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title} named>
      <LeadCard lead={lead} />
      <LinkedRecords customer={lead.customer} opportunity={lead.opportunity} />
      <ActionList title={t('actions.title')} items={actions} />
      <RecordActivities record={{ leadId: lead.id }} />
      <ReasonSheet
        {...disqualify}
        title={t('crm.leads.disqualifyTitle')}
        message={t('crm.leads.disqualifyMessage')}
        label={t('crm.leads.fields.reason')}
        required
        maxLength={500}
        confirmLabel={t('crm.leads.actions.disqualify')}
        destructive
      />
    </ScreenContainer>
  );
}
