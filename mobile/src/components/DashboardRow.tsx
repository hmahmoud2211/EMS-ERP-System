import { useTranslation } from 'react-i18next';
import { Pressable, View } from 'react-native';

import { createStyles } from '@/theme';

import { AppText } from './AppText';

export interface DashboardRowProps {
  title: string;
  /** A second line, such as when; formatted already. */
  detail?: string;
  /** Makes the row a button, such as one that opens the record. */
  onPress?: () => void;
}

/** One of the few records that a `DashboardWidget` shows, such as an announcement. */
export function DashboardRow({ title, detail, onPress }: DashboardRowProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const content = (
    <>
      <AppText variant="bodyStrong" numberOfLines={2}>
        {title}
      </AppText>
      {detail && (
        <AppText variant="caption" tone="secondary" numberOfLines={2}>
          {detail}
        </AppText>
      )}
    </>
  );
  if (!onPress) {
    return (
      <View style={styles.row} accessible>
        {content}
      </View>
    );
  }
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={[title, detail].filter(Boolean).join(t('app.listSeparator'))}
      style={({ pressed }) => [styles.row, styles.button, pressed && styles.pressed]}
    >
      {content}
    </Pressable>
  );
}

const useStyles = createStyles(({ spacing, layout }) => ({
  row: { gap: spacing.xxs },
  button: { minHeight: layout.minTouchTarget, justifyContent: 'center' },
  pressed: { opacity: layout.opacity.pressed },
}));
