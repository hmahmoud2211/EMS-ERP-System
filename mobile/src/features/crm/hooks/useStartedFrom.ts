import { useLocalSearchParams } from 'expo-router';

import { customers, leads, opportunities } from './useCrmQueries';
import { useCrmText } from './useCrmText';

/** The record whose page a new activity was started from, from the route; null without one. */
export function useStartedFrom() {
  const text = useCrmText();
  const { customerId, leadId, opportunityId } = useLocalSearchParams<{
    customerId?: string;
    leadId?: string;
    opportunityId?: string;
  }>();
  const customer = customers.useOne(customerId).data;
  const lead = leads.useOne(leadId).data;
  const opportunity = opportunities.useOne(opportunityId).data;
  if (opportunityId) {
    return {
      body: { opportunity_id: opportunityId },
      name: opportunity?.title ?? null,
      customerId: opportunity?.customer.id ?? null,
    };
  }
  if (leadId) {
    const name = lead?.subject ?? null;
    return { body: { lead_id: leadId }, name, customerId: lead?.customer?.id ?? null };
  }
  if (customerId) {
    return { body: { customer_id: customerId }, name: text.named(customer), customerId };
  }
  return null;
}
