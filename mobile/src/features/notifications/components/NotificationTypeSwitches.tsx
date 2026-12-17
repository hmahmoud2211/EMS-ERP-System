import { View } from 'react-native';

import { AppSwitch, AppText } from '@/components';
import { createStyles } from '@/theme';

import type { NotificationTypeRow } from '../hooks/useNotificationTypesScreen';

/** One kind of notification: whether it is sent, and by which other ways than the app. */
export function NotificationTypeSwitches({ title, note, switches }: NotificationTypeRow) {
  const styles = useStyles();
  return (
    <View style={styles.type}>
      <AppText variant="bodyStrong" accessibilityRole="header">
        {title}
      </AppText>
      {note && (
        <AppText variant="caption" tone="secondary">
          {note}
        </AppText>
      )}
      {switches.map(({ key, ...control }) => (
        <AppSwitch key={key} {...control} variant="plain" />
      ))}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  type: { gap: spacing.xs, padding: spacing.lg },
}));
