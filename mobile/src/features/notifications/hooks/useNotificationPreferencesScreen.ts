import { useTranslation } from 'react-i18next';

import { apiErrorMessage } from '@/api';
import { useToast } from '@/components';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';

import {
  type NotificationChannel,
  notificationPreferencesApi,
  type PreferenceChange,
} from '../api/notificationsApi';
import { preferenceKeys, useNotificationPreferencesQuery } from './useNotificationQueries';

export interface ChannelSwitch {
  channel: NotificationChannel;
  label: string;
  enabled: boolean;
  /** Why it can't be turned off, if it can't. */
  description?: string;
  disabled: boolean;
  onValueChange: (enabled: boolean) => void;
}

/**
 * Which kinds of notifications also reach the user by email and push. Each always shows in the
 * app; only the ways the organization sends a kind are offered.
 */
export function useNotificationPreferencesScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const query = useNotificationPreferencesQuery();
  const change = useStepUpMutation(
    (changes: PreferenceChange[]) => notificationPreferencesApi.change(changes),
    [preferenceKeys.all],
  );
  const kinds = (query.data ?? []).map((kind) => ({
    key: kind.type_code,
    title: kind.title,
    channels: kind.channels
      .filter((each) => each.available)
      .map(({ channel, enabled, locked }): ChannelSwitch => ({
        channel,
        label: t(`notifications.channels.${channel}`),
        enabled,
        description: locked ? t('notifications.preferences.locked') : undefined,
        disabled: locked || change.isPending,
        onValueChange: (next) =>
          change.mutate([{ type_code: kind.type_code, channel, enabled: next }], {
            onError: (error) => toast(apiErrorMessage(error, t)),
          }),
      })),
  }));
  return { query, kinds };
}
