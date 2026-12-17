import type { ReactNode } from 'react';
import { Pressable } from 'react-native';
import Swipeable, { type SwipeableMethods } from 'react-native-gesture-handler/ReanimatedSwipeable';

import { createStyles, type StatusTone, useTheme } from '@/theme';
import { haptics } from '@/utils/haptics';

import { AppIcon, type AppIconName } from './AppIcon';
import { AppText } from './AppText';

export interface SwipeAction {
  /** Translated and short: "Mark as read". */
  label: string;
  icon: AppIconName;
  tone?: StatusTone;
  onPress: () => void;
}

export interface SwipeRowProps {
  action: SwipeAction;
  children: ReactNode;
}

/**
 * A row that is pulled towards its start to find one quick, harmless action behind it. It is a
 * shortcut only: the row gives a screen reader the same action, and nothing that needs a second
 * thought belongs here. `ListItem`'s `swipe` draws it.
 */
export function SwipeRow({ action, children }: SwipeRowProps) {
  const styles = useStyles();
  const { status, direction } = useTheme();
  const { label, icon, tone = 'info', onPress } = action;
  const tint = { backgroundColor: status[tone].bg };
  const ink = { color: status[tone].fg };
  const button = (_progress: unknown, _moved: unknown, row: SwipeableMethods) => (
    <Pressable
      onPress={() => {
        haptics.select();
        row.close();
        onPress();
      }}
      // The row itself says it: this one is out of sight.
      accessibilityElementsHidden
      importantForAccessibility="no-hide-descendants"
      style={[styles.action, tint]}
    >
      <AppIcon name={icon} color={status[tone].fg} />
      <AppText variant="micro" align="center" numberOfLines={2} style={ink}>
        {label}
      </AppText>
    </Pressable>
  );
  return (
    <Swipeable
      {...(direction === 'rtl' ? { renderLeftActions: button } : { renderRightActions: button })}
      friction={1.5}
      overshootFriction={8}
      childrenContainerStyle={styles.row}
    >
      {children}
    </Swipeable>
  );
}

const useStyles = createStyles(({ colors, spacing }) => ({
  row: { backgroundColor: colors.surfaceElevated },
  action: {
    width: spacing.huge * 2,
    alignItems: 'center',
    justifyContent: 'center',
    gap: spacing.xs,
    paddingHorizontal: spacing.sm,
  },
}));
