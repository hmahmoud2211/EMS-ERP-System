import { AppCard, AppSwitch, AppText } from '@/components';

import type { NotificationTypeRow } from '../hooks/useNotificationTypesScreen';

/** One kind of notification: whether it is sent, and by which other ways than the app. */
export function NotificationTypeSwitches({ title, note, switches }: NotificationTypeRow) {
  return (
    <AppCard title={title}>
      {note && <AppText tone="secondary">{note}</AppText>}
      {switches.map(({ key, ...control }) => (
        <AppSwitch key={key} {...control} />
      ))}
    </AppCard>
  );
}
