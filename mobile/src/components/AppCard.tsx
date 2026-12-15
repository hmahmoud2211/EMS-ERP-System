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

const useStyles = createStyles(({ colors, spacing, radius, layout }) => ({
  card: {
    gap: spacing.sm,
    padding: spacing.lg,
    borderRadius: radius.lg,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.border,
    backgroundColor: colors.surface,
  },
}));
