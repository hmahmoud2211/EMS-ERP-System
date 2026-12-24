import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { useListSearch } from '@/hooks/useListSearch';
import { useRecordAction } from '@/hooks/useRecordAction';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import { activitiesApi, type ActivityRead } from '../api/crmApi';
import { ACTIVITY_KINDS } from '../utils/looks';
import { useActivityText } from './useActivityText';
import { activities, PLAN, VIEW } from './useCrmQueries';
import { useCrmText } from './useCrmText';
import { useMine } from './useMine';
import { useViewFilter } from '@/hooks/useViewFilter';

// What is ahead starts with what is due first, and what was done with the latest.
const ORDER = { planned: 'scheduled_at', done: '-scheduled_at' } as const;
const TABS = ['planned', 'done'] as const;

/** Calls, meetings, and follow-ups over all records: what is planned, and what was done. */
export function useActivitiesScreen() {
  const { t } = useTranslation();
  const text = useCrmText();
  const status = useLifecycleLabel();
  const describe = useActivityText();
  const { can } = usePermissions();
  const allowed = can(VIEW);
  const [tab, setTab] = useState<(typeof TABS)[number]>('planned');
  const search = useListSearch();
  const mine = useMine();
  const view = useViewFilter(t('crm.activities.fields.kind'), [
    ...(mine ? [mine] : []),
    ...ACTIVITY_KINDS.map((kind) => ({ value: kind, label: text.kind(kind), filters: { kind } })),
  ]);
  const complete = useRecordAction(
    ({ id, version }: { id: string; version: number }, headers) =>
      activitiesApi.act(id, 'complete', { version }, headers),
    [activities.keys.all],
  );
  return {
    list: {
      allowed,
      search,
      filtered: search.filtered || view.filtered,
      onClearFilters: () => {
        search.clear();
        view.clear();
      },
      query: activities.useList(search.term, allowed, {
        status: tab,
        sort: ORDER[tab],
        ...view.filters,
      }),
      create: can(PLAN) && {
        label: t('crm.activities.new'),
        onPress: () => router.push(ROUTES.newCrmActivity),
      },
    },
    tabs: {
      tabs: TABS.map((value) => ({ value, label: t(`crm.activities.tabs.${value}`) })),
      value: tab,
      onChange: setTab,
    },
    filter: view.filter,
    empty: t(`crm.activities.empty.${tab}`),
    row: (activity: ActivityRead) => {
      const { title, kind, scheduled, icon, status: stands, with: about } = describe(activity);
      const subtitle = joinDetails([kind, about]);
      const { id, version } = activity;
      return {
        title,
        subtitle,
        meta: scheduled,
        icon,
        /** Only what is late stands out: the tab says the rest. */
        status: stands === 'overdue' ? stands : null,
        accessibilityLabel: [title, subtitle, scheduled, status(stands)].join(
          t('app.listSeparator'),
        ),
        onPress: () => router.push({ pathname: ROUTES.crmActivity, params: { activityId: id } }),
        swipe:
          activity.can_change && activity.status === 'planned'
            ? {
                label: t('crm.activities.actions.complete'),
                icon: 'check' as const,
                tone: 'success' as const,
                onPress: () =>
                  void complete.run({
                    send: { id, version },
                    done: t('crm.activities.completed'),
                  }),
              }
            : undefined,
      };
    },
  };
}
