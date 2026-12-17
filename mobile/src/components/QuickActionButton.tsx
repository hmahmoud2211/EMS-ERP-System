import { createStyles } from '@/theme';

import { AppText } from './AppText';
import { IconTile, type IconTileProps } from './IconTile';
import { PressableScale } from './PressableScale';

export interface QuickActionButtonProps {
  /** A translated verb and its object: "New request". */
  label: string;
  icon: IconTileProps['icon'];
  tone?: IconTileProps['tone'];
  onPress: () => void;
}

/** Something to start, as a tile in a grid: its icon over a short label. */
export function QuickActionButton({ label, icon, tone, onPress }: QuickActionButtonProps) {
  const styles = useStyles();
  return (
    <PressableScale
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={label}
      style={styles.tile}
    >
      <IconTile icon={icon} tone={tone} size="lg" />
      <AppText variant="caption" align="center" numberOfLines={2} style={styles.label}>
        {label}
      </AppText>
    </PressableScale>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout, typography }) => ({
  tile: {
    flexGrow: 1,
    alignItems: 'center',
    gap: spacing.sm,
    paddingHorizontal: spacing.xs,
    paddingVertical: spacing.md,
    borderRadius: radius.lg,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.border,
    backgroundColor: colors.surfaceElevated,
  },
  // Two lines for every label, so the tiles of a row line up.
  label: { minHeight: (typography.caption.lineHeight ?? 0) * 2 },
}));
