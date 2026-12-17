import { Pressable, View } from 'react-native';
import Animated, { useAnimatedStyle, withSpring } from 'react-native-reanimated';

import { createStyles, useTheme } from '@/theme';

import { AppIcon, type AppIconName } from './AppIcon';
import { AppText } from './AppText';

export interface NavItem {
  key: string;
  /** Translated and short. */
  title: string;
  icon: AppIconName;
  selected: boolean;
  /** How many things wait there, formatted: "3" or "99+". */
  badge?: string;
  /** Read out: the title, and what waits. */
  accessibilityLabel: string;
  onPress: () => void;
}

/** One destination of `GlassBottomNav`: its icon, which lifts a little while chosen, and name. */
export function GlassBottomNavItem({ item }: { item: NavItem }) {
  const styles = useStyles();
  const { colors, layout, motion, spacing } = useTheme();
  const { selected } = item;
  const { snappy } = motion.spring;
  const rise = -spacing.xxs;
  const lifted = useAnimatedStyle(() => ({
    transform: [{ translateY: withSpring(selected ? rise : 0, snappy) }],
  }));
  return (
    <Pressable
      onPress={item.onPress}
      accessibilityRole="button"
      accessibilityLabel={item.accessibilityLabel}
      accessibilityState={{ selected }}
      style={styles.item}
    >
      <Animated.View style={[styles.icon, lifted]}>
        <AppIcon
          name={item.icon}
          size="lg"
          color={selected ? colors.primary : colors.textSecondary}
        />
        {item.badge && (
          <View style={styles.badge}>
            <AppText variant="micro" maxFontSizeMultiplier={1} style={styles.count}>
              {item.badge}
            </AppText>
          </View>
        )}
      </Animated.View>
      <AppText
        variant="micro"
        tone={selected ? 'link' : 'secondary'}
        numberOfLines={1}
        maxFontSizeMultiplier={layout.maxFontScale.dense}
      >
        {item.title}
      </AppText>
    </Pressable>
  );
}

const useStyles = createStyles(({ colors, status, spacing, radius, layout, iconSize }) => ({
  item: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: spacing.xxs },
  icon: { width: iconSize.lg },
  badge: {
    position: 'absolute',
    top: -spacing.xs,
    // Over the icon's end corner, and growing away from it.
    start: iconSize.lg / 2 + spacing.xxs,
    minWidth: spacing.lg + spacing.xxs,
    alignItems: 'center',
    paddingHorizontal: spacing.xs,
    borderRadius: radius.pill,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.surface,
    backgroundColor: status.danger.fg,
  },
  count: { color: colors.surface },
}));
