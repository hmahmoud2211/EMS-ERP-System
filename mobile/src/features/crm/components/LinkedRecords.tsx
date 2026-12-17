import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ListGroup, ListItem } from '@/components';
import { ROUTES } from '@/config/routes';

import type { CustomerSummary } from '../api/crmApi';
import { useCrmText } from '../hooks/useCrmText';

interface Titled {
  id: string;
  number: string;
}

export interface LinkedRecordsProps {
  customer?: CustomerSummary | null;
  lead?: (Titled & { subject: string }) | null;
  opportunity?: (Titled & { title: string }) | null;
}

/** The records that another one is about, or came from, each opening its own page. */
export function LinkedRecords({ customer, lead, opportunity }: LinkedRecordsProps) {
  const { t } = useTranslation();
  const text = useCrmText();
  return (
    <ListGroup title={t('crm.linked')}>
      {customer && (
        <ListItem
          title={text.named(customer) ?? customer.number}
          subtitle={t('crm.customers.one')}
          icon="handshake-outline"
          onPress={() =>
            router.push({ pathname: ROUTES.customer, params: { customerId: customer.id } })
          }
        />
      )}
      {opportunity && (
        <ListItem
          title={opportunity.title}
          subtitle={t('crm.opportunities.one')}
          icon="bullseye-arrow"
          onPress={() =>
            router.push({ pathname: ROUTES.opportunity, params: { opportunityId: opportunity.id } })
          }
        />
      )}
      {lead && (
        <ListItem
          title={lead.subject}
          subtitle={t('crm.leads.one')}
          icon="star-outline"
          onPress={() => router.push({ pathname: ROUTES.lead, params: { leadId: lead.id } })}
        />
      )}
    </ListGroup>
  );
}
