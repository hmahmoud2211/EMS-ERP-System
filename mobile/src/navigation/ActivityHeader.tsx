import { router } from 'expo-router';
import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { Pressable, View } from 'react-native';

import { AppText } from '@/components';
import { ROUTES } from '@/config/routes';
import { useFormatters } from '@/localization';
import { createStyles, useTheme } from '@/theme';
import { haptics } from '@/utils/haptics';

import { TabHeader } from './TabHeader';
import { type TabModel, useTabModels } from './tabs';

export interface ActivityHeaderProps {
  /** Which of Activity's two lists is on screen. */
  tab: 'notifications' | 'requests';
  /** Buttons after the search. */
  actions?: ReactNode;
}

/**
 * The top of Activity (D-116): what happened, and what people ask for, as two titles side by side.
 * The one on screen is the heading; the other opens its list, and says what waits there.
 */
export function ActivityHeader({ tab, actions }: ActivityHeaderProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { layout } = useTheme();
  const format = useFormatters();
  const models = useTabModels().filter(
    ({ name, hidden }) => !hidden && (name === 'notifications' || name === 'requests'),
  );
  if (models.length < 2) return <TabHeader title={t(`nav.tabs.${tab}`)} actions={actions} />;
  const other = ({ name, title, waiting }: TabModel) => {
    const count = format.number(waiting);
    return (
      <Pressable
        key={name}
        onPress={() => {
          haptics.select();
          router.navigate(ROUTES[name]);
        }}
        accessibilityRole="button"
        accessibilityLabel={waiting > 0 ? t('nav.badgeLabel', { label: title, count }) : title}
        style={styles.other}
      >
        <AppText
          variant="title"
          tone="secondary"
          numberOfLines={1}
          maxFontSizeMultiplier={layout.maxFontScale.fixed}
        >
          {title}
        </AppText>
        {waiting > 0 && <View style={styles.dot} />}
      </Pressable>
    );
  };
  return (
    <TabHeader actions={actions}>
      <View style={styles.titles}>
        {models.map((model) =>
          model.name === tab ? (
            <AppText
              key={tab}
              variant="title"
              accessibilityRole="header"
              numberOfLines={1}
              maxFontSizeMultiplier={layout.maxFontScale.fixed}
            >
              {model.title}
            </AppText>
          ) : (
            other(model)
          ),
        )}
      </View>
    </TabHeader>
  );
}

const useStyles = createStyles(({ status, spacing, radius, layout }) => ({
  titles: { flexDirection: 'row', alignItems: 'center', gap: spacing.lg },
  other: {
    flexDirection: 'row',
    alignItems: 'center',
    flexShrink: 1,
    gap: spacing.xs,
    minHeight: layout.minTouchTarget,
  },
  dot: {
    width: spacing.sm,
    height: spacing.sm,
    borderRadius: radius.pill,
    backgroundColor: status.danger.solid,
  },
}));
