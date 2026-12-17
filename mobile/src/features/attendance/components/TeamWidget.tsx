import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { AppText, DashboardWidget, SegmentedBar } from '@/components';
import { ROUTES } from '@/config/routes';
import { useToday } from '@/hooks/useToday';

import { board } from '../hooks/useAttendanceQueries';
import { countTeam, TEAM_PARTS } from '../utils/teamParts';

// As many as one request has (API_CONVENTIONS §5).
const MOST = 100;

/** On Home, for whoever may see other people's attendance: where everybody stands today. Not of
 * more people than one request has: a part of them would pass for all. */
export function TeamWidget() {
  const { t } = useTranslation();
  const today = useToday();
  const query = board.useList('', true, { date: today, limit: MOST });
  const counts = countTeam(query.items, today);
  const parts = TEAM_PARTS.map(({ part, tone }) => ({
    key: part,
    label: t(`attendance.team.${part}`),
    count: counts[part],
    tone,
  }));
  return (
    <DashboardWidget
      title={t('attendance.team.title')}
      icon="account-group-outline"
      tone="info"
      onPress={() => router.push(ROUTES.attendanceBoard)}
      query={query}
    >
      {query.hasNextPage || query.items.length === 0 ? (
        <AppText tone="secondary">
          {t(query.hasNextPage ? 'attendance.team.tooMany' : 'attendance.team.nobody')}
        </AppText>
      ) : (
        <SegmentedBar parts={parts} />
      )}
    </DashboardWidget>
  );
}
