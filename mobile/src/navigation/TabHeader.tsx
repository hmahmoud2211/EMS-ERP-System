import { router } from 'expo-router';
import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppText, IconButton } from '@/components';
import { ROUTES } from '@/config/routes';
import { usePermissions } from '@/permissions';
import { createStyles } from '@/theme';

export interface TabHeaderProps {
  /** Translated, such as "Modules"; or the title's own layout as `children`. */
  title?: string;
  children?: ReactNode;
  /** Buttons after the search. */
  actions?: ReactNode;
}

/** The top of a tab's screen: its title, and the search through everything where it is on. Pass it
 * as ScreenContainer's `header`. */
export function TabHeader({ title, children, actions }: TabHeaderProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { moduleOn } = usePermissions();
  return (
    <View style={styles.row}>
      <View style={styles.title}>
        {children ?? (
          <AppText variant="headline" accessibilityRole="header" numberOfLines={1}>
            {title}
          </AppText>
        )}
      </View>
      {moduleOn('search') && (
        <IconButton
          icon="magnify"
          variant="surface"
          label={t('modules.search.title')}
          onPress={() => router.push(ROUTES.search)}
        />
      )}
      {actions}
    </View>
  );
}

const useStyles = createStyles(({ spacing, layout }) => ({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    minHeight: layout.minTouchTarget,
  },
  title: { flex: 1 },
}));
