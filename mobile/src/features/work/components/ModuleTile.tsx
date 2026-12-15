import { useTranslation } from 'react-i18next';
import { Pressable } from 'react-native';

import { AppIcon, AppText } from '@/components';
import type { ModuleEntry } from '@/config/modules';
import { createStyles } from '@/theme';

interface ModuleTileProps {
  entry: ModuleEntry;
  onPress: (entry: ModuleEntry) => void;
}

/** One module on the Work tab: its icon and name. */
export function ModuleTile({ entry, onPress }: ModuleTileProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  return (
    <Pressable
      onPress={() => onPress(entry)}
      accessibilityRole="button"
      style={({ pressed }) => [styles.tile, pressed && styles.pressed]}
    >
      <AppIcon name={entry.icon} size="lg" />
      <AppText variant="label" style={styles.label}>
        {t(entry.titleKey)}
      </AppText>
      <AppIcon name="chevron-right" />
    </Pressable>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout }) => ({
  tile: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    minHeight: layout.minTouchTarget,
    padding: spacing.md,
    borderRadius: radius.md,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.border,
    backgroundColor: colors.surface,
  },
  pressed: { backgroundColor: colors.surfaceMuted },
  label: { flex: 1 },
}));
