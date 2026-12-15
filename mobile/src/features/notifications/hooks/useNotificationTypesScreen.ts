import { useTranslation } from 'react-i18next';

import { wholeListQuery } from '@/api';
import { useListSearch } from '@/hooks/useListSearch';
import { useRecordAction } from '@/hooks/useRecordAction';
import { usePermissions } from '@/permissions';
import { matchesTerm } from '@/utils/matchesTerm';

import {
  notificationTypesApi,
  type TypeSetting,
  type TypeSettingChange,
} from '../api/notificationsApi';
import {
  notificationTypeKeys,
  preferenceKeys,
  useNotificationTypesQuery,
} from './useNotificationQueries';

const SWITCHES = ['enabled', 'email_enabled', 'push_enabled'] as const;

/**
 * Which kinds of notifications the organization sends, and how. A mandatory one, such as a
 * security notice, always shows in the app and goes by email.
 */
export function useNotificationTypesScreen() {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const allowed = can('notifications.types.manage');
  const list = useNotificationTypesQuery(allowed);
  const search = useListSearch();
  const { run, sending } = useRecordAction(
    ({ code, body }: { code: string; body: TypeSettingChange }) =>
      notificationTypesApi.change(code, body),
    // People choose among the ways a kind is sent.
    [notificationTypeKeys.all, preferenceKeys.all],
  );

  const row = (type: TypeSetting) => ({
    title: type.title,
    note: type.mandatory ? t('notifications.types.mandatory') : undefined,
    switches: SWITCHES.map((name) => ({
      key: name,
      label: t(`notifications.types.${name}`),
      value: type[name],
      disabled:
        sending ||
        (type.mandatory && name !== 'push_enabled') ||
        (!type.enabled && name !== 'enabled'),
      onValueChange: (value: boolean) => {
        const { enabled, email_enabled, push_enabled } = type;
        const body = { enabled, email_enabled, push_enabled, [name]: value };
        void run({ send: { code: type.type_code, body }, done: t('records.done.saved') });
      },
    })),
  });

  const rows = (list.data ?? []).filter((type) => matchesTerm(search.term, [type.title]));
  return { allowed, search, query: wholeListQuery(list, rows), row };
}

export type NotificationTypeRow = ReturnType<ReturnType<typeof useNotificationTypesScreen>['row']>;
