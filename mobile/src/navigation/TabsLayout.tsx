import { Tabs } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { AppIcon } from '@/components';
import { useAccessibleModules } from '@/permissions';
import { useTheme } from '@/theme';

import { TABS, type TabName } from './tabs';

/** The tab bar (D-027): Home and More always; Work when the user can open a Work module. */
export function TabsLayout() {
  const { t } = useTranslation();
  const theme = useTheme();
  const workModules = useAccessibleModules('work');
  const hidden: ReadonlySet<TabName> = new Set(workModules.length === 0 ? ['work'] : []);
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: theme.colors.primary,
        tabBarInactiveTintColor: theme.colors.textSecondary,
        tabBarLabelStyle: theme.typography.micro,
        tabBarStyle: { backgroundColor: theme.colors.surface, borderTopColor: theme.colors.border },
      }}
    >
      {TABS.map((tab) => (
        <Tabs.Screen
          key={tab.name}
          name={tab.name}
          options={{
            title: t(tab.titleKey),
            href: hidden.has(tab.name) ? null : undefined,
            tabBarIcon: ({ focused }) => (
              <AppIcon
                name={tab.icon}
                color={focused ? theme.colors.primary : theme.colors.textSecondary}
              />
            ),
          }}
        />
      ))}
    </Tabs>
  );
}
