import { BlurTargetView } from 'expo-blur';
import { Tabs } from 'expo-router';
import { type ComponentRef, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { GlassBottomNav } from '@/components';
import { QuickActionsSheet, useQuickActions } from '@/features/quick-actions';
import { BlurTargetContext } from '@/hooks/useGlassKind';
import { createStyles } from '@/theme';
import { haptics } from '@/utils/haptics';

import { TabsContext } from './tabs';
import { useBottomNav } from './useBottomNav';
import { useLiveUpdates } from './useLiveUpdates';
import { useTabs } from './useTabs';

// Drawn over the tabs instead, so the content scrolls under its glass.
const NO_BAR = () => null;
const NO_HEADER = { headerShown: false };

/**
 * The tabs and, over them, the floating navigation (D-027, D-116, DESIGN_SYSTEM §10): the tabs the
 * user can open, with their badges, and what they can start from anywhere.
 */
export function TabsLayout() {
  const { t } = useTranslation();
  const styles = useStyles();
  const tabs = useTabs();
  const items = useBottomNav(tabs);
  const actions = useQuickActions();
  const [starting, setStarting] = useState(false);
  const content = useRef<ComponentRef<typeof View>>(null);
  useLiveUpdates(tabs.some((tab) => tab.name === 'notifications' && !tab.hidden));
  const start = () => {
    haptics.open();
    setStarting(true);
  };
  const action = { label: t('nav.quick.title'), open: starting, onPress: start };
  return (
    <TabsContext value={tabs}>
      <View style={styles.fill}>
        <BlurTargetView ref={content} style={styles.fill}>
          <Tabs screenOptions={NO_HEADER} tabBar={NO_BAR}>
            {tabs.map((tab) => (
              <Tabs.Screen
                key={tab.name}
                name={tab.name}
                options={{ title: tab.title, href: tab.hidden ? null : undefined }}
              />
            ))}
          </Tabs>
        </BlurTargetView>
        <BlurTargetContext value={content}>
          <GlassBottomNav items={items} action={actions.length > 0 ? action : undefined} />
        </BlurTargetContext>
      </View>
      <QuickActionsSheet visible={starting} onClose={() => setStarting(false)} actions={actions} />
    </TabsContext>
  );
}

const useStyles = createStyles(() => ({ fill: { flex: 1 } }));
