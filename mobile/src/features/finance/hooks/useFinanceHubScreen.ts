import { useHubSections } from '@/hooks/useHubSections';

import { FINANCE_LINKS } from '../constants/financeLinks';

/** The ledger and what it is built on, as far as the user may open it. */
export function useFinanceHubScreen() {
  return useHubSections(FINANCE_LINKS);
}
