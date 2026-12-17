import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { queryClient } from '@/api';
import { ROUTES } from '@/config/routes';
import { useOwnRecords } from '@/features/quick-actions';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { useSessionSummary } from '@/hooks/useSessionSummary';
import { useTimeZone } from '@/localization';
import { canShowEntry, type EntryRequirement } from '@/permissions';
import { wallTimeOf } from '@/utils/zonedTime';

import { HOME_WIDGETS } from '../constants/homeWidgets';
import { dayPart } from '../utils/dayPart';

/**
 * Home (SCREEN_INVENTORY §2): the dashboard system's widgets the user may see (Rule §4), and
 * what the account must do before the API opens the rest of the app (D-063). A required
 * password change never reaches Home: the protected layout holds the user on its screen.
 */
export function useHomeScreen() {
  const { t } = useTranslation();
  const timeZone = useTimeZone();
  const summary = useSessionSummary();
  const bootstrap = useBootstrapQuery().data;
  const own = useOwnRecords();
  if (!summary || !bootstrap) return null;
  const shows = (requires?: EntryRequirement) => canShowEntry(requires, bootstrap, own);
  return {
    greeting: t(`home.greeting.${dayPart(wallTimeOf(new Date(), timeZone).time)}`),
    name: summary.displayName,
    mfaRequired: summary.mfaEnrollmentRequired,
    setUpMfa: () => router.push(ROUTES.twoStep),
    attends: shows({ module: 'attendance', own: 'attendance' }),
    widgets: HOME_WIDGETS.filter((widget) => shows(widget.requires)),
    notifies: shows({ module: 'notifications' }),
    /** Everything on it, and what waits in the tabs. */
    refresh: () => queryClient.refetchQueries({ type: 'active' }),
  };
}
