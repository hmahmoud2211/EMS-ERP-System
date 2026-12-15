import { useTranslation } from 'react-i18next';

import { ListItem, StatusBadge } from '@/components';
import { useFormatters } from '@/localization';

import type { NotificationRead } from '../api/notificationsApi';

export interface NotificationRowProps {
  notification: NotificationRead;
  onPress: () => void;
}

/** One notification, in the language it was asked for: what happened, and when. */
export function NotificationRow({ notification, onPress }: NotificationRowProps) {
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
      icon={urgent ? 'alert-circle-outline' : readAt ? 'bell-outline' : 'bell-badge-outline'}
      trailing={readAt === null && <StatusBadge label={t('notifications.new')} tone="info" />}
      accessibilityLabel={[...marks, title, body, when]
        .filter(Boolean)
        .join(t('app.listSeparator'))}
      onPress={onPress}
    />
  );
}
