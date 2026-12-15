import { Tabs } from 'expo-router';

import { AppIcon } from '@/components';
import { useTheme } from '@/theme';

import { useLiveUpdates } from './useLiveUpdates';
import { useTabs } from './useTabs';

/** The tab bar (D-027, DESIGN_SYSTEM §10): the tabs the user can open, with their badges. */
export function TabsLayout() {
  const { colors, typography, status } = useTheme();
  const tabs = useTabs();
  useLiveUpdates(tabs.some((tab) => tab.name === 'notifications' && !tab.hidden));
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: colors.primary,
        tabBarInactiveTintColor: colors.textSecondary,
        tabBarLabelStyle: typography.micro,
        tabBarStyle: { backgroundColor: colors.surface, borderTopColor: colors.border },
        tabBarBadgeStyle: { backgroundColor: status.danger.fg, color: colors.surface },
      }}
    >
      {tabs.map((tab) => (
        <Tabs.Screen
          key={tab.name}
          name={tab.name}
          options={{
            title: tab.title,
            href: tab.hidden ? null : undefined,
            tabBarBadge: tab.badge,
            tabBarAccessibilityLabel: tab.label,
            tabBarIcon: ({ focused }) => (
              <AppIcon name={tab.icon} color={focused ? colors.primary : colors.textSecondary} />
            ),
          }}
        />
      ))}
    </Tabs>
  );
}
