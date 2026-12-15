import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppText, IconButton } from '@/components';
import { ROUTES } from '@/config/routes';
import { usePermissions } from '@/permissions';
import { createStyles } from '@/theme';

export interface TabHeaderProps {
  /** Translated, such as "Work". */
  title: string;
}

/** The top of a tab's screen: its title, and the search through everything where it is on. */
export function TabHeader({ title }: TabHeaderProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { moduleOn } = usePermissions();
  return (
    <View style={styles.row}>
      <AppText variant="headline" accessibilityRole="header" style={styles.title}>
        {title}
      </AppText>
      {moduleOn('search') && (
        <IconButton
          icon="magnify"
          label={t('modules.search.title')}
          onPress={() => router.push(ROUTES.search)}
        />
      )}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  title: { flex: 1 },
}));
