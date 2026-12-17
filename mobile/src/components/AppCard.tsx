import type { ReactNode } from 'react';
import { View } from 'react-native';

import { createStyles } from '@/theme';

import { AppText } from './AppText';

export interface AppCardProps {
  children: ReactNode;
  /** A short heading, already translated. */
  title?: string;
}

/** A surface that groups related content (DESIGN_SYSTEM §9). */
export function AppCard({ children, title }: AppCardProps) {
  const styles = useStyles();
  return (
    <View style={styles.card}>
      {title && (
        <AppText variant="label" tone="secondary" accessibilityRole="header">
          {title}
        </AppText>
      )}
      {children}
    </View>
  );
}

// A raised surface (DESIGN_SYSTEM §5): a hairline in both modes, and a soft shadow in light mode;
// in dark mode, where shadows barely show, the elevated colour lifts the card instead.
const useStyles = createStyles(({ colors, spacing, radius, layout, elevation }) => ({
  card: {
    gap: spacing.md,
    padding: spacing.lg,
    borderRadius: radius.lg,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.border,
    backgroundColor: colors.surfaceElevated,
    ...elevation.level1,
  },
}));
