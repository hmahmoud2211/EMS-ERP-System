import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { useSessionSummary } from '@/hooks/useSessionSummary';

import { HOME_WIDGETS } from '../constants/homeWidgets';
import { canShowWidget } from '../utils/widgetAccess';
import { useOwnRecords } from './useOwnRecords';

/**
 * Home (SCREEN_INVENTORY §2): the dashboard system's widgets the user may see (Rule §4), and
 * what the account must do before the API opens the rest of the app (D-063). A required
 * password change never reaches Home: the protected layout holds the user on its screen.
 */
export function useHomeScreen() {
  const { t } = useTranslation();
  const summary = useSessionSummary();
  const bootstrap = useBootstrapQuery().data;
  const own = useOwnRecords();
  if (!summary || !bootstrap) return null;
  return {
    greeting: t('home.greeting', { name: summary.displayName }),
    organizationName: summary.organizationName,
    mfaRequired: summary.mfaEnrollmentRequired,
    setUpMfa: () => router.push(ROUTES.twoStep),
    widgets: HOME_WIDGETS.filter((widget) => canShowWidget(widget.requires, bootstrap, own)),
  };
}
