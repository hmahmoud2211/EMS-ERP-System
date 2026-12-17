import { Children, isValidElement, type ReactNode, use } from 'react';
import { View } from 'react-native';
import { SafeAreaInsetsContext } from 'react-native-safe-area-context';

import { createStyles, useTheme } from '@/theme';

export interface ActionBarProps {
  /** One or two buttons; the primary goes last, so it sits at the end edge. */
  children: ReactNode;
}

/** The sticky bar under a form or detail screen (DESIGN_SYSTEM §9), its buttons as wide as it is.
 * Pass it as ScreenContainer's `footer`, so it stays above the keyboard and outside the scrolling
 * content. */
export function ActionBar({ children }: ActionBarProps) {
  const styles = useStyles();
  const { spacing } = useTheme();
  const bottom = use(SafeAreaInsetsContext)?.bottom ?? 0;
  const clear = { paddingBottom: Math.max(bottom, spacing.md) };
  const buttons = Children.toArray(children).filter(isValidElement);
  return (
    <View style={[styles.bar, clear]}>
      <View style={styles.row}>
        {buttons.map((button) => (
          <View key={button.key} style={styles.button}>
            {button}
          </View>
        ))}
      </View>
    </View>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout, glass }) => ({
  bar: {
    alignItems: 'center',
    paddingHorizontal: layout.screenGutter,
    paddingTop: spacing.md,
    borderTopStartRadius: radius.xl,
    borderTopEndRadius: radius.xl,
    backgroundColor: colors.surfaceElevated,
    boxShadow: glass.shadow,
  },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    width: '100%',
    maxWidth: layout.maxFormWidth,
  },
  button: { flex: 1 },
}));
