import { useTranslation } from 'react-i18next';
import { Pressable, View } from 'react-native';

import { createStyles } from '@/theme';

import { AppText } from './AppText';

export interface HeroMessageProps {
  /** Translated. */
  message: string;
  onRetry?: () => void;
}

/** Why something isn't on a `HeroCard`, such as a failed request, with Retry: in its colours. */
export function HeroMessage({ message, onRetry }: HeroMessageProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  return (
    <View style={styles.row}>
      <AppText variant="caption" style={styles.text}>
        {message}
      </AppText>
      {onRetry && (
        <Pressable
          onPress={onRetry}
          accessibilityRole="button"
          accessibilityLabel={t('actions.retry')}
          style={({ pressed }) => [styles.retry, pressed && styles.pressed]}
        >
          <AppText variant="label" style={styles.label}>
            {t('actions.retry')}
          </AppText>
        </Pressable>
      )}
    </View>
  );
}

const useStyles = createStyles(({ hero, spacing, radius, layout }) => ({
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  text: { flex: 1, color: hero.textMuted },
  retry: {
    minHeight: layout.minTouchTarget,
    justifyContent: 'center',
    paddingHorizontal: spacing.lg,
    borderRadius: radius.pill,
    borderWidth: layout.borderWidth.thin,
    borderColor: hero.border,
    backgroundColor: hero.fill,
  },
  pressed: { opacity: layout.opacity.pressed },
  label: { color: hero.text },
}));
