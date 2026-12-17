import { View } from 'react-native';

import { createStyles } from '@/theme';

/** The hairline between a group's rows, in line with their text's start edge. */
export function ListSeparator() {
  const styles = useStyles();
  return <View style={styles.line} />;
}

const useStyles = createStyles(({ colors, spacing, layout }) => ({
  line: {
    height: layout.borderWidth.thin,
    marginStart: spacing.lg,
    backgroundColor: colors.border,
  },
}));
