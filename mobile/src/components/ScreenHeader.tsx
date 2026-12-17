import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { ROUTES } from '@/config/routes';
import { goBack } from '@/navigation/goBack';
import { createStyles } from '@/theme';

import { AppText } from './AppText';
import { IconButton } from './IconButton';

/**
 * The top of a screen pushed above the tabs: the way back, and its title in the middle. Opened
 * from a link, with no screen before it, the way back is Home. `ScreenContainer`'s `title` draws
 * it, so every pushed screen has the same one on both platforms.
 */
export function ScreenHeader({ title }: { title: string }) {
  const { t } = useTranslation();
  const styles = useStyles();
  return (
    <View style={styles.row}>
      <IconButton
        icon="chevron-left"
        variant="surface"
        label={t('actions.goBack')}
        onPress={() => goBack(ROUTES.home)}
      />
      <AppText
        variant="subtitle"
        align="center"
        numberOfLines={1}
        accessibilityRole="header"
        style={styles.title}
      >
        {title}
      </AppText>
      <View style={styles.balance} />
    </View>
  );
}

const useStyles = createStyles(({ spacing, layout }) => ({
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  title: { flex: 1 },
  // As wide as the button, so the title is in the middle of the screen.
  balance: { width: layout.minTouchTarget },
}));
