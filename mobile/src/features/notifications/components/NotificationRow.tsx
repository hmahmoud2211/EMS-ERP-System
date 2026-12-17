import { useTranslation } from 'react-i18next';

import { IconTile, ListItem, StatusBadge } from '@/components';
import { useFormatters } from '@/localization';

import type { NotificationRead } from '../api/notificationsApi';
import { notificationLook } from '../utils/notificationLook';

export interface NotificationRowProps {
  notification: NotificationRead;
  onPress: () => void;
  /** Marks it as read without opening it. */
  onRead: () => void;
}

/** One notification, in the language it was asked for: what happened, and when. */
export function NotificationRow({ notification, onPress, onRead }: NotificationRowProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const { title, body, priority, read_at: readAt } = notification;
  const urgent = priority === 'high';
  const when = format.dateTime(notification.created_at);
  const marks = [readAt === null && t('notifications.new'), urgent && t('notifications.urgent')];
  return (
    <ListItem
      title={title}
      subtitle={body}
      meta={when}
      leading={<IconTile {...notificationLook(notification)} />}
      trailing={readAt === null && <StatusBadge label={t('notifications.new')} tone="info" />}
      accessibilityLabel={[...marks, title, body, when]
        .filter(Boolean)
        .join(t('app.listSeparator'))}
      onPress={onPress}
      swipe={
        readAt === null
          ? { label: t('notifications.markRead'), icon: 'check', onPress: onRead }
          : undefined
      }
    />
  );
}
