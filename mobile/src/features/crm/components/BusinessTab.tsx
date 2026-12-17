import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { usePermissions } from '@/permissions';

import type { CustomerRead } from '../api/crmApi';
import { CREATE, leads, opportunities } from '../hooks/useCrmQueries';
import { useLeadRow } from '../hooks/useLeadRow';
import { useOpportunityRow } from '../hooks/useOpportunityRow';
import { LeadRow } from './LeadRow';
import { OpportunityRow } from './OpportunityRow';
import { RelatedGroup } from './RelatedGroup';

/** What a customer may buy: the opportunities and the leads of it that the user sees. */
export function BusinessTab({ customer }: { customer: CustomerRead }) {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const opportunity = useOpportunityRow();
  const lead = useLeadRow();
  const of = { customer_id: customer.id };
  // One out of use takes nothing new.
  const adds = can(CREATE) && customer.status === 'active';
  const params = { customerId: customer.id };
  return (
    <>
      <RelatedGroup
        title={t('crm.opportunities.title')}
        query={opportunities.useList('', true, of)}
        empty={t('crm.opportunities.none')}
        add={
          adds && {
            label: t('crm.opportunities.new'),
            onPress: () => router.push({ pathname: ROUTES.newOpportunity, params }),
          }
        }
        renderItem={(item) => <OpportunityRow item={opportunity(item)} ofCustomer />}
      />
      <RelatedGroup
        title={t('crm.leads.title')}
        query={leads.useList('', true, of)}
        empty={t('crm.leads.none')}
        add={
          adds && {
            label: t('crm.leads.new'),
            onPress: () => router.push({ pathname: ROUTES.newLead, params }),
          }
        }
        renderItem={(item) => <LeadRow item={lead(item)} />}
      />
    </>
  );
}
