import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordAction } from '@/hooks/useRecordAction';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';

import { activitiesApi, type ActivityRead } from '../api/crmApi';
import { activities, VIEW } from './useCrmQueries';

const REFRESH = [activities.keys.all];

/** One call, meeting, or follow-up: completing it says what came of it. */
export function useActivityScreen() {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const { activityId = '' } = useLocalSearchParams<{ activityId: string }>();
  const [asking, setAsking] = useState(false);
  const allowed = can(VIEW);
  const query = activities.useOne(activityId, allowed);
  const activity = query.data;
  const complete = useStepUpMutation(
    ({ id, ...body }: { id: string; version: number; result?: string }, headers) =>
      activitiesApi.act(id, 'complete', body, headers),
    REFRESH,
  );
  const reopen = useRecordAction(
    ({ id, version }: { id: string; version: number }, headers) =>
      activitiesApi.act(id, 'reopen', { version }, headers),
    REFRESH,
  );
  const removing = useDeleteAction({
    send: activitiesApi.remove,
    refresh: REFRESH,
    record: activity?.can_change ? activity : null,
    name: activity?.subject ?? '',
    message: t('crm.activities.deleteMessage'),
    onDeleted: () => goBack(ROUTES.crmActivities),
  });
  const items = ({ id, version, status, kind }: ActivityRead): ActionItem[] => [
    ...(status === 'planned'
      ? [
          {
            key: 'complete',
            label: t('crm.activities.actions.complete'),
            icon: 'check-circle-outline' as const,
            onPress: () => setAsking(true),
          },
        ]
      : []),
    {
      key: 'edit',
      label: t('actions.edit'),
      icon: 'pencil-outline',
      onPress: () => router.push({ pathname: ROUTES.editCrmActivity, params: { activityId: id } }),
    },
    // A note was never ahead.
    ...(status === 'done' && kind !== 'note'
      ? [
          {
            key: 'reopen',
            label: t('crm.activities.actions.reopen'),
            icon: 'backup-restore' as const,
            onPress: () =>
              void reopen.run({ send: { id, version }, done: t('crm.activities.reopened') }),
          },
        ]
      : []),
  ];
  return {
    allowed,
    query,
    activity,
    actions: activity?.can_change ? [...items(activity), ...removing] : [],
    complete: {
      visible: asking,
      onClose: () => setAsking(false),
      onSubmit: async (result: string | null) => {
        if (!activity) return;
        const { id, version } = activity;
        // Left out, what was written before stays.
        await complete.mutateAsync({ id, version, ...(result === null ? {} : { result }) });
        setAsking(false);
      },
    },
  };
}
