import { Pressable, View } from 'react-native';
import Animated from 'react-native-reanimated';

import { useSlidingPill } from '@/hooks/useSlidingPill';
import { createStyles, useTheme } from '@/theme';
import { haptics } from '@/utils/haptics';

import { AppText } from './AppText';

export interface AppTab<Value extends string> {
  value: Value;
  /** Translated and short: the tabs share one row. */
  label: string;
  /** Something waiting there, already formatted, such as "3". */
  badge?: string;
}

export interface AppTabsProps<Value extends string> {
  tabs: readonly AppTab<Value>[];
  value: Value;
  onChange: (value: Value) => void;
}

/** Two to four views of one screen, side by side (DESIGN_SYSTEM §9), such as "Unread" and "All":
 * the mark behind the chosen one slides to the next. */
export function AppTabs<Value extends string>({ tabs, value, onChange }: AppTabsProps<Value>) {
  const styles = useStyles();
  const { spacing } = useTheme();
  const index = tabs.findIndex((tab) => tab.value === value);
  const { sliding, onLayout } = useSlidingPill(index, tabs.length, spacing.xxs);
  return (
    <View style={styles.box}>
      <View style={styles.row} accessibilityRole="tablist" onLayout={onLayout}>
        <Animated.View style={[styles.mark, sliding]} pointerEvents="none" />
        {tabs.map((tab) => {
          const selected = tab.value === value;
          return (
            <Pressable
              key={tab.value}
              onPress={() => {
                if (!selected) haptics.select();
                onChange(tab.value);
              }}
              accessibilityRole="tab"
              accessibilityLabel={[tab.label, tab.badge].filter(Boolean).join(', ')}
              accessibilityState={{ selected }}
              style={styles.tab}
            >
              <AppText
                variant="label"
                tone={selected ? 'primary' : 'secondary'}
                align="center"
                numberOfLines={1}
              >
                {tab.badge ? `${tab.label} (${tab.badge})` : tab.label}
              </AppText>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout, elevation }) => ({
  box: {
    padding: spacing.xs,
    borderRadius: radius.lg,
    backgroundColor: colors.surfaceMuted,
  },
  row: { flexDirection: 'row', gap: spacing.xxs },
  mark: {
    position: 'absolute',
    top: 0,
    bottom: 0,
    start: 0,
    borderRadius: radius.md,
    backgroundColor: colors.surfaceElevated,
    ...elevation.level1,
  },
  tab: {
    flex: 1,
    minHeight: layout.minTouchTarget - spacing.xs,
    paddingHorizontal: spacing.sm,
    alignItems: 'center',
    justifyContent: 'center',
  },
}));
