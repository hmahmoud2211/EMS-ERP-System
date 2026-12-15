import { View } from 'react-native';

import { createStyles } from '@/theme';

import { AppButton } from './AppButton';
import { AppText } from './AppText';

export interface SectionHeaderProps {
  title: string;
  /** One low-emphasis action at the end edge, such as "See all". */
  action?: { label: string; onPress: () => void };
}

/** The heading of a group of rows, cards, or fields. */
export function SectionHeader({ title, action }: SectionHeaderProps) {
  const styles = useStyles();
  return (
    <View style={styles.row}>
      <AppText variant="subtitle" accessibilityRole="header" style={styles.title}>
        {title}
      </AppText>
      {action && <AppButton label={action.label} onPress={action.onPress} variant="tertiary" />}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  title: { flex: 1 },
}));
