import { View } from 'react-native';

import { createStyles } from '@/theme';

import { AppButton } from './AppButton';
import { AppText } from './AppText';

export interface SectionHeaderProps {
  title: string;
  /** One low-emphasis action at the end edge, such as "See all"; `accessibilityLabel` says what
   * it is about where the label alone wouldn't, such as "Add". */
  action?: { label: string; accessibilityLabel?: string; onPress: () => void };
}

/** The heading of a group of rows, cards, or fields. */
export function SectionHeader({ title, action }: SectionHeaderProps) {
  const styles = useStyles();
  return (
    <View style={styles.row}>
      <AppText variant="subtitle" accessibilityRole="header" style={styles.title}>
        {title}
      </AppText>
      {action && <AppButton {...action} variant="tertiary" />}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  title: { flex: 1 },
}));
