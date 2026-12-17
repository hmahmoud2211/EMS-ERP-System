import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { NoticeCard } from '@/components';
import { ROUTES } from '@/config/routes';

import type { ShownWeek } from '../hooks/useOwnWeek';

/** What stands between a week and its approval: entries that aren't sent yet, a change that
 * wasn't accepted, and why an approved sheet was opened again. */
export function WeekNotices({ week }: { week: ShownWeek }) {
  const { t } = useTranslation();
  const reason = week.sheet?.reopen_reason;
  return (
    <>
      {week.undecided && (
        <NoticeCard
          tone="warning"
          title={t('timesheets.notices.undecided')}
          message={t('timesheets.notices.undecidedMessage')}
          action={{
            label: t('timesheets.notices.decide'),
            onPress: () => router.push(ROUTES.sync),
          }}
        />
      )}
      {week.kept && (
        <NoticeCard
          title={t('timesheets.notices.kept')}
          message={t('timesheets.notices.keptMessage')}
        />
      )}
      {reason && (
        <NoticeCard tone="warning" title={t('timesheets.notices.reopened')} message={reason} />
      )}
    </>
  );
}
