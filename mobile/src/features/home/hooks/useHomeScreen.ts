import { useTranslation } from 'react-i18next';

import { useSessionSummary } from '@/hooks/useSessionSummary';

export interface HomeScreenState {
  greeting: string;
  organizationName: string | null;
  /**
   * What the account must do before the API opens the rest of the app (D-063). A required
   * password change never reaches Home: the protected layout holds the user on its screen.
   */
  notices: string[];
}

/**
 * Home before the dashboard system (P1-23): who is signed in, where, and what the account still
 * needs. The protected layout only shows it once the bootstrap has arrived.
 */
export function useHomeScreen(): HomeScreenState | null {
  const { t } = useTranslation();
  const summary = useSessionSummary();
  if (!summary) return null;
  const notices: string[] = [];
  if (summary.mfaEnrollmentRequired) notices.push(t('home.notices.mfaEnrollment'));
  return {
    greeting: t('home.greeting', { name: summary.displayName }),
    organizationName: summary.organizationName,
    notices,
  };
}
