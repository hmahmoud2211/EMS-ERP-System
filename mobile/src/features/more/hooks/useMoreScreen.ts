import { useConfirmSignOut } from '@/hooks/useConfirmSignOut';
import { useSessionSummary } from '@/hooks/useSessionSummary';

/** More before profile, preferences, and Administration (P1-23, P1-24): the account and sign-out. */
export function useMoreScreen() {
  const summary = useSessionSummary();
  const confirmSignOut = useConfirmSignOut();
  return { summary, confirmSignOut };
}
