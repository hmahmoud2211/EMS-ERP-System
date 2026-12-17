import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useRecordAction } from '@/hooks/useRecordAction';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { type WorkCalendarRead, workCalendarsApi } from '../api/workCalendarsApi';
import { AFTER_WORK_CALENDAR_CHANGE } from './useWorkCalendarQueries';

type Change = 'make-default' | 'delete';

/** Changing a work calendar: never deleting the default one, which another must replace first. */
export function useWorkCalendarActions(calendar: WorkCalendarRead | undefined): ActionItem[] {
  const { t } = useTranslation();
  const localized = useLocalizedName();
  const { can } = usePermissions();
  const action = useRecordAction(
    async ({ id, change, version }: { id: string; change: Change; version: number }, headers) => {
      if (change === 'delete') await workCalendarsApi.remove(id);
      else await workCalendarsApi.act(id, change, { version }, headers);
    },
    AFTER_WORK_CALENDAR_CHANGE,
  );
  if (!calendar || !can('calendar.work_calendars.manage')) return [];
  const { id, version } = calendar;
  const name = localized(calendar.name_en, calendar.name_ar);
  const edit: ActionItem = {
    key: 'edit',
    label: t('actions.edit'),
    icon: 'pencil-outline',
    onPress: () =>
      router.push({ pathname: ROUTES.editWorkCalendar, params: { workCalendarId: id } }),
  };
  if (calendar.is_default) return [edit];
  const makeDefault = () =>
    action.run({
      send: { id, change: 'make-default', version },
      confirm: {
        title: t('calendar.workCalendars.makeDefaultTitle', { name }),
        message: t('calendar.workCalendars.makeDefaultMessage'),
        confirmLabel: t('calendar.workCalendars.makeDefault'),
      },
      done: t('records.done.saved'),
    });
  const remove = async () => {
    const worked = await action.run({
      send: { id, change: 'delete', version },
      confirm: {
        title: t('records.confirm.deleteTitle', { name }),
        message: t('calendar.workCalendars.deleteMessage'),
        confirmLabel: t('actions.delete'),
        destructive: true,
      },
      done: t('records.done.deleted'),
    });
    if (worked && router.canGoBack()) router.back();
  };
  return [
    edit,
    {
      key: 'default',
      label: t('calendar.workCalendars.makeDefault'),
      icon: 'check-circle-outline',
      onPress: () => void makeDefault(),
    },
    {
      key: 'delete',
      label: t('actions.delete'),
      icon: 'delete-outline',
      destructive: true,
      onPress: () => void remove(),
    },
  ];
}
