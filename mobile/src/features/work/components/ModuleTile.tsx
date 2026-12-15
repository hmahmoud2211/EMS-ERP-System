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
  const title = t(entry.titleKey);
  return (
    // Named explicitly: iOS would otherwise read the icons' glyphs into the button's name.
    <Pressable
      onPress={() => onPress(entry)}
      accessibilityRole="button"
      accessibilityLabel={title}
      style={({ pressed }) => [styles.tile, pressed && styles.pressed]}
    >
      <AppIcon name={entry.icon} size="lg" />
      <AppText variant="label" style={styles.label}>
        {title}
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
