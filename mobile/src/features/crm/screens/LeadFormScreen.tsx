import { FormScreen } from '@/components';

import { LeadFields } from '../components/LeadFields';
import { useLeadFormScreen } from '../hooks/useLeadFormScreen';

/** A new lead, or a lead's details: the route says which (`/new` or `/edit`). */
export function LeadFormScreen() {
  const { screen, fields } = useLeadFormScreen();
  return (
    <FormScreen {...screen}>
      <LeadFields {...fields} />
    </FormScreen>
  );
}
