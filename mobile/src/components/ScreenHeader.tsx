import { useTranslation } from 'react-i18next';
import { View } from 'react-native';
import Animated, {
  Extrapolation,
  interpolate,
  type SharedValue,
  useAnimatedStyle,
} from 'react-native-reanimated';

import { ROUTES } from '@/config/routes';
import { goBack } from '@/navigation/goBack';
import { createStyles, useTheme } from '@/theme';

import { AppText } from './AppText';
import { IconButton } from './IconButton';

export interface ScreenHeaderProps {
  title: string;
  /** How far the content has scrolled, where it starts with the title itself: the header's comes
   * once that one has gone under it, and a screen reader hears only the content's. */
  scrolled?: SharedValue<number>;
}

/**
 * The top of a screen pushed above the tabs: the way back, and its title in the middle. Opened
 * from a link, with no screen before it, the way back is Home. `ScreenContainer`'s `title` draws
 * it, so every pushed screen has the same one on both platforms.
 */
export function ScreenHeader({ title, scrolled }: ScreenHeaderProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { spacing } = useTheme();
  const gone = spacing.huge;
  const shown = useAnimatedStyle(() => ({
    opacity: scrolled
      ? interpolate(scrolled.value, [gone, gone * 2], [0, 1], Extrapolation.CLAMP)
      : 1,
  }));
  const twice = scrolled !== undefined;
  return (
    <View style={styles.row}>
      <IconButton
        icon="chevron-left"
        variant="surface"
        label={t('actions.goBack')}
        onPress={() => goBack(ROUTES.home)}
      />
      <Animated.View
        style={[styles.title, shown]}
        accessibilityElementsHidden={twice}
        importantForAccessibility={twice ? 'no-hide-descendants' : 'auto'}
      >
        <AppText variant="subtitle" align="center" numberOfLines={1} accessibilityRole="header">
          {title}
        </AppText>
      </Animated.View>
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
