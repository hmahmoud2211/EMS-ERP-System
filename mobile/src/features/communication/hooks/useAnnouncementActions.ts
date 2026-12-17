import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordAction } from '@/hooks/useRecordAction';
import { goBack } from '@/navigation/goBack';

import { type AnnouncementRead, announcementsApi } from '../api/announcementsApi';
import { AFTER_CHANGE } from './useAnnouncementQueries';
import { useAnnouncementText } from './useAnnouncementText';

type Change = 'publish' | 'withdraw';

/** What whoever writes it may still do with it (D-111): a draft is published, once, or deleted;
 * a published one can be corrected, and taken back for good. */
export function useAnnouncementActions(item: AnnouncementRead | undefined): ActionItem[] {
  const { t } = useTranslation();
  const text = useAnnouncementText();
  const { run } = useRecordAction(
    ({ id, change, version }: { id: string; change: Change; version: number }, headers) =>
      announcementsApi.act(id, change, { version }, headers),
    AFTER_CHANGE,
  );
  const isDraft = item?.status === 'draft';
  const remove = useDeleteAction({
    send: announcementsApi.remove,
    refresh: AFTER_CHANGE,
    record: item,
    name: item ? text.title(item) : '',
    message: t('communication.deleteMessage'),
    onDeleted: () => goBack(ROUTES.announcements),
  });
  if (!item || !item.can_manage || item.status === 'withdrawn') return [];
  const { id, version } = item;
  const change = (name: Change, icon: ActionItem['icon']): ActionItem => ({
    key: name,
    label: t(`communication.${name}.action`),
    icon,
    destructive: name === 'withdraw',
    onPress: () =>
      void run({
        send: { id, change: name, version },
        confirm: {
          title: t(`communication.${name}.title`),
          message: t(`communication.${name}.message`, { audience: text.audience(item) }),
          confirmLabel: t(`communication.${name}.action`),
          destructive: name === 'withdraw',
        },
        done: t(`communication.${name}.done`),
      }),
  });
  const edit: ActionItem = {
    key: 'edit',
    label: t('actions.edit'),
    icon: 'pencil-outline',
    onPress: () =>
      router.push({ pathname: ROUTES.editAnnouncement, params: { announcementId: id } }),
  };
  return isDraft
    ? [change('publish', 'bullhorn-outline'), edit, ...remove]
    : [edit, change('withdraw', 'undo-variant')];
}
