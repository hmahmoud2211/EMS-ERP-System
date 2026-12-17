import { use } from 'react';
import { View } from 'react-native';
import Animated, { useAnimatedStyle, withTiming } from 'react-native-reanimated';
import { SafeAreaInsetsContext } from 'react-native-safe-area-context';

import { useKeyboardShown } from '@/hooks/useKeyboardShown';
import { navBarOffset, navBarSpace } from '@/hooks/useScreenFrame';
import { useSlidingPill } from '@/hooks/useSlidingPill';
import { createStyles, useTheme } from '@/theme';

import { GlassBottomNavAction, type NavAction } from './GlassBottomNavAction';
import { GlassBottomNavItem, type NavItem } from './GlassBottomNavItem';
import { GlassSurface } from './GlassSurface';

export type { NavAction, NavItem };

export interface GlassBottomNavProps {
  items: readonly NavItem[];
  /** In the middle, when there is anything to start. */
  action?: NavAction;
}

/**
 * The app's floating navigation (DESIGN_SYSTEM §10, §11): a glass pill that stays put while the
 * content scrolls under it, and leaves while the keyboard is up. The layout of the tabs draws it
 * once; screens keep clear of it with `ScreenContainer`'s `inTabs`.
 */
export function GlassBottomNav({ items, action }: GlassBottomNavProps) {
  const styles = useStyles();
  const theme = useTheme();
  const safeBottom = use(SafeAreaInsetsContext)?.bottom ?? 0;
  const hidden = useKeyboardShown();
  const middle = Math.ceil(items.length / 2);
  const chosen = items.findIndex((item) => item.selected);
  const index = action && chosen >= middle ? chosen + 1 : chosen;
  const { sliding, onLayout } = useSlidingPill(index, items.length + (action ? 1 : 0), 0);
  const { normal } = theme.motion.duration;
  const away = navBarSpace(safeBottom, theme);
  const leaving = useAnimatedStyle(
    () => ({ transform: [{ translateY: withTiming(hidden ? away : 0, { duration: normal }) }] }),
    [hidden, away, normal],
  );
  const place = { bottom: navBarOffset(safeBottom, theme) };
  const row = (part: readonly NavItem[]) =>
    part.map((item) => <GlassBottomNavItem key={item.key} item={item} />);
  return (
    <Animated.View
      style={[styles.layer, place, leaving]}
      pointerEvents={hidden ? 'none' : 'box-none'}
      testID="bottom-nav"
    >
      <GlassSurface radius="xxl" elevation="floating" style={styles.bar}>
        <View style={styles.row} onLayout={onLayout}>
          <Animated.View style={[styles.mark, sliding]} pointerEvents="none" />
          {row(items.slice(0, middle))}
          {action && <GlassBottomNavAction action={action} />}
          {row(items.slice(middle))}
        </View>
      </GlassSurface>
    </Animated.View>
  );
}

const useStyles = createStyles(({ glass, spacing, radius, layout }) => ({
  layer: {
    position: 'absolute',
    start: layout.navBar.margin,
    end: layout.navBar.margin,
    alignItems: 'center',
  },
  bar: {
    width: '100%',
    maxWidth: layout.navBar.maxWidth,
    height: layout.navBar.height,
    padding: spacing.xs + spacing.xxs,
  },
  row: { flex: 1, flexDirection: 'row' },
  mark: {
    position: 'absolute',
    top: 0,
    bottom: 0,
    start: 0,
    borderRadius: radius.xl,
    backgroundColor: glass.selected,
  },
}));
