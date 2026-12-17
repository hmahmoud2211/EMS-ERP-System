import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppAvatar, AppText, IconButton, PressableScale } from '@/components';
import { ROUTES } from '@/config/routes';
import { useFormatters } from '@/localization';
import { TabHeader } from '@/navigation/TabHeader';
import { useTabModels } from '@/navigation/tabs';
import { createStyles } from '@/theme';

export interface HomeHeaderProps {
  /** Translated, for the time of day. */
  greeting: string;
  name: string;
}

/** The top of Home: who is signed in, the search, and the notifications. */
export function HomeHeader({ greeting, name }: HomeHeaderProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const format = useFormatters();
  const tab = useTabModels().find((model) => model.name === 'notifications');
  const label = t('nav.tabs.notifications');
  const unread = tab?.waiting ?? 0;
  return (
    <TabHeader
      actions={
        tab &&
        !tab.hidden && (
          <IconButton
            icon="bell-outline"
            variant="surface"
            label={
              unread > 0 ? t('nav.badgeLabel', { label, count: format.number(unread) }) : label
            }
            dot={unread > 0}
            onPress={() => router.navigate(ROUTES.notifications)}
          />
        )
      }
    >
      <View style={styles.row}>
        <PressableScale
          onPress={() => router.push(ROUTES.profile)}
          accessibilityRole="button"
          accessibilityLabel={t('home.widgets.profile')}
          style={styles.avatar}
        >
          <AppAvatar name={name} />
        </PressableScale>
        <View style={styles.names}>
          <AppText variant="caption" tone="secondary" numberOfLines={1}>
            {greeting}
          </AppText>
          <AppText variant="subtitle" accessibilityRole="header" numberOfLines={1}>
            {name}
          </AppText>
        </View>
      </View>
    </TabHeader>
  );
}

const useStyles = createStyles(({ spacing, layout }) => ({
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  avatar: {
    minWidth: layout.minTouchTarget,
    minHeight: layout.minTouchTarget,
    alignItems: 'center',
    justifyContent: 'center',
  },
  names: { flex: 1 },
}));
