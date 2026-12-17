import { createStyles } from '@/theme';

import { AppText } from './AppText';
import { PressableScale } from './PressableScale';
import { SkeletonBlock } from './states/SkeletonBlock';

export interface HeroTileProps {
  /** Translated: "Away today". */
  label: string;
  /** Formatted; null while it is on its way. */
  value: string | null;
  /** Both together, read out. */
  accessibilityLabel: string;
  onPress: () => void;
}

/** One of the figures on a `HeroCard`, and the way to what is behind it. */
export function HeroTile({ label, value, accessibilityLabel, onPress }: HeroTileProps) {
  const styles = useStyles();
  return (
    <PressableScale
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel}
      style={styles.tile}
    >
      {value === null ? (
        <SkeletonBlock shape="metric" width="half" onHero />
      ) : (
        <AppText variant="metric" numberOfLines={1} adjustsFontSizeToFit style={styles.value}>
          {value}
        </AppText>
      )}
      <AppText variant="micro" numberOfLines={2} style={styles.label}>
        {label}
      </AppText>
    </PressableScale>
  );
}

const useStyles = createStyles(({ hero, spacing, radius, layout }) => ({
  tile: {
    flexGrow: 1,
    gap: spacing.xxs,
    padding: spacing.md,
    borderRadius: radius.md,
    borderWidth: layout.borderWidth.thin,
    borderColor: hero.border,
    backgroundColor: hero.fill,
  },
  value: { color: hero.text },
  label: { color: hero.textMuted },
}));
