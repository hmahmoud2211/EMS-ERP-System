import { Pressable, View } from 'react-native';

import { createStyles } from '@/theme';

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

/** Two to four views of one screen, side by side (DESIGN_SYSTEM §9), such as "Unread" and "All". */
export function AppTabs<Value extends string>({ tabs, value, onChange }: AppTabsProps<Value>) {
  const styles = useStyles();
  return (
    <View style={styles.row} accessibilityRole="tablist">
      {tabs.map((tab) => {
        const selected = tab.value === value;
        return (
          <Pressable
            key={tab.value}
            onPress={() => onChange(tab.value)}
            accessibilityRole="tab"
            accessibilityLabel={[tab.label, tab.badge].filter(Boolean).join(', ')}
            accessibilityState={{ selected }}
            style={[styles.tab, selected && styles.selected]}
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
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout, elevation }) => ({
  row: {
    flexDirection: 'row',
    padding: spacing.xxs,
    gap: spacing.xxs,
    borderRadius: radius.md,
    backgroundColor: colors.surfaceMuted,
  },
  tab: {
    flex: 1,
    minHeight: layout.minTouchTarget,
    paddingHorizontal: spacing.sm,
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: radius.md,
  },
  selected: { backgroundColor: colors.surfaceElevated, ...elevation.level1 },
}));
