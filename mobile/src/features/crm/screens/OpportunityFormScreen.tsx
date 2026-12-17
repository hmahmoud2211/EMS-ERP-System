import { FormScreen } from '@/components';

import { OpportunityFields } from '../components/OpportunityFields';
import { useOpportunityFormScreen } from '../hooks/useOpportunityFormScreen';

/** A new opportunity, or an opportunity's details: the route says which (`/new` or `/edit`). */
export function OpportunityFormScreen() {
  const { screen, fields } = useOpportunityFormScreen();
  return (
    <FormScreen {...screen}>
      <OpportunityFields {...fields} />
    </FormScreen>
  );
}
