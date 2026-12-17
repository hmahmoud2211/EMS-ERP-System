import type { AppIconName, IconTileProps } from '@/components';
import { CATEGORY_TONES } from '@/config/categoryTones';
import { MODULES } from '@/config/modules';

import type { NotificationRead } from '../api/notificationsApi';

export interface NotificationLook {
  icon: AppIconName;
  tone: NonNullable<IconTileProps['tone']>;
}

/** A notification by the module it is from, such as `leave` of `leave.cancelled`; what matters most
 * stands out, whatever it is from. */
export function notificationLook({
  type_code: type,
  priority,
}: Pick<NotificationRead, 'type_code' | 'priority'>): NotificationLook {
  if (priority === 'high') return { icon: 'alert-circle-outline', tone: 'danger' };
  const module = MODULES.find(({ id }) => id === type.split('.')[0]);
  return module
    ? { icon: module.icon, tone: CATEGORY_TONES[module.category] }
    : { icon: 'bell-outline', tone: 'neutral' };
}
