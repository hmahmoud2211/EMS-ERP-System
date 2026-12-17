import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import { useMomentText } from '@/hooks/useMomentText';
import { joinDetails } from '@/localization';

import type { ActivityRead } from '../api/crmApi';
import { ACTIVITY_ICONS } from '../utils/looks';
import { useCrmText } from './useCrmText';

/** How an activity shows in a list or on a timeline: what, with whom, when, and by whom. */
export function useActivityText() {
  const { t } = useTranslation();
  const text = useCrmText();
  const moment = useMomentText();
  return useCallback(
    (activity: ActivityRead) => {
      const planned = activity.status === 'planned';
      const late = planned && new Date(activity.scheduled_at) < new Date();
      const about = activity.opportunity?.title ?? activity.lead?.subject;
      return {
        title: activity.subject,
        with: joinDetails([text.named(activity.customer), about]),
        when: joinDetails([
          moment(activity.scheduled_at),
          late && t('lifecycle.overdue'),
          activity.owner?.display_name,
        ]),
        kind: text.kind(activity.kind),
        status: late ? 'overdue' : activity.status,
        icon: ACTIVITY_ICONS[activity.kind],
        tone: late ? ('danger' as const) : planned ? ('info' as const) : ('success' as const),
      };
    },
    [t, text, moment],
  );
}
