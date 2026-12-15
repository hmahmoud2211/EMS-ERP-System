import type { ReactNode } from 'react';
import { View } from 'react-native';

import { createStyles } from '@/theme';

export interface ActionBarProps {
  /** One or two buttons; the primary goes last, so it sits at the end edge. */
  children: ReactNode;
}

/** The sticky bar under a form or detail screen (DESIGN_SYSTEM §9). Pass it as ScreenContainer's
 * `footer`, so it stays above the keyboard and outside the scrolling content. */
export function ActionBar({ children }: ActionBarProps) {
  const styles = useStyles();
  return <View style={styles.bar}>{children}</View>;
}

const useStyles = createStyles(({ colors, spacing, layout }) => ({
  bar: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
    gap: spacing.sm,
    paddingHorizontal: layout.screenGutter,
    paddingVertical: spacing.md,
    borderTopWidth: layout.borderWidth.thin,
    borderTopColor: colors.border,
    backgroundColor: colors.surface,
  },
}));
