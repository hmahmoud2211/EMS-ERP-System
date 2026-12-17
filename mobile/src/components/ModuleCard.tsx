import { View } from 'react-native';

import { createStyles } from '@/theme';

import { AppText } from './AppText';
import { IconTile, type IconTileProps } from './IconTile';
import { PressableScale } from './PressableScale';

export interface ModuleCardProps {
  /** Translated: "Leave". */
  title: string;
  /** Translated; what is in it, in a few words. */
  about: string;
  icon: IconTileProps['icon'];
  tone?: IconTileProps['tone'];
  onPress: () => void;
}

/** A part of the app, as a card in a `BentoGrid` (DESIGN_SYSTEM §9). It is as tall as its row. */
export function ModuleCard({ title, about, icon, tone, onPress }: ModuleCardProps) {
  const styles = useStyles();
  return (
    <PressableScale
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={title}
      accessibilityHint={about}
      style={styles.card}
    >
      <IconTile icon={icon} tone={tone} size="lg" />
      <View style={styles.text}>
        <AppText variant="bodyStrong">{title}</AppText>
        <AppText variant="caption" tone="secondary" numberOfLines={3}>
          {about}
        </AppText>
      </View>
    </PressableScale>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout, elevation }) => ({
  card: {
    flexGrow: 1,
    gap: spacing.md,
    padding: spacing.lg,
    borderRadius: radius.lg,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.border,
    backgroundColor: colors.surfaceElevated,
    ...elevation.level1,
  },
  text: { gap: spacing.xxs },
}));
