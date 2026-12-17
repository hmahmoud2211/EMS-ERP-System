import { useTranslation } from 'react-i18next';
import { Pressable, View } from 'react-native';

import { apiErrorMessage } from '@/api';
import { AppIcon, AppText, HeroMessage, ProgressRing, SkeletonBlock } from '@/components';
import { createStyles, useTheme } from '@/theme';

import { useTodayPanel } from '../hooks/useTodayPanel';

/** On Home's overview card: where the user stands today, and how much of their day is over.
 * Checking in and out is behind the heading. */
export function TodayPanel() {
  const { t } = useTranslation();
  const styles = useStyles();
  const { hero } = useTheme();
  const { query, text, kept, progress, open } = useTodayPanel();
  const { data, error, fetchStatus } = query;
  const details = [text.since, text.outAt, text.plan, progress?.label, kept].filter(Boolean);
  return (
    <View style={styles.panel}>
      <Pressable
        onPress={open}
        accessibilityRole="button"
        accessibilityLabel={t('modules.attendance.title')}
        style={({ pressed }) => [styles.heading, pressed && styles.pressed]}
      >
        <AppIcon name="account-clock-outline" color={hero.text} />
        <AppText variant="label" style={styles.title}>
          {t('modules.attendance.title')}
        </AppText>
        <AppIcon name="chevron-right" color={hero.textMuted} />
      </Pressable>
      {data !== undefined ? (
        <View style={styles.today}>
          <View style={styles.words}>
            <AppText variant="title" accessibilityLiveRegion="polite" style={styles.headline}>
              {text.headline}
            </AppText>
            {details.map((line) => (
              <AppText key={line} variant="caption" style={styles.detail}>
                {line}
              </AppText>
            ))}
          </View>
          {progress && (
            <ProgressRing share={progress.share} onHero>
              <AppText variant="label" maxFontSizeMultiplier={1} style={styles.headline}>
                {progress.percent}
              </AppText>
            </ProgressRing>
          )}
        </View>
      ) : error ? (
        <HeroMessage message={apiErrorMessage(error, t)} onRetry={() => void query.refetch()} />
      ) : fetchStatus === 'paused' ? (
        <HeroMessage message={t('states.offlineMessage')} />
      ) : (
        <View
          style={styles.words}
          accessibilityRole="progressbar"
          accessibilityLabel={t('app.loading')}
        >
          <SkeletonBlock shape="metric" width="wide" onHero />
          <SkeletonBlock width="half" onHero />
        </View>
      )}
    </View>
  );
}

const useStyles = createStyles(({ hero, spacing, layout }) => ({
  panel: { gap: spacing.xs },
  heading: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    minHeight: layout.minTouchTarget,
  },
  pressed: { opacity: layout.opacity.pressed },
  title: { flex: 1, color: hero.text },
  today: { flexDirection: 'row', alignItems: 'center', gap: spacing.lg },
  words: { flex: 1, gap: spacing.xs },
  headline: { color: hero.text },
  detail: { color: hero.textMuted },
}));
