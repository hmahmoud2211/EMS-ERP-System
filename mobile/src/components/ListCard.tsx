import type { ReactNode } from 'react';
import { View } from 'react-native';

import { createStyles } from '@/theme';

/** One record of a list on its own card: a hairline and no shadow, which many rows would pay for. */
export function ListCard({ children }: { children: ReactNode }) {
  return <View style={useStyles().card}>{children}</View>;
}

/** The space between two of them. */
export function ListGap() {
  return <View style={useStyles().gap} />;
}

const useStyles = createStyles(({ colors, spacing, radius, layout }) => ({
  card: {
    overflow: 'hidden',
    borderRadius: radius.lg,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.border,
    backgroundColor: colors.surfaceElevated,
  },
  gap: { height: spacing.sm },
}));
