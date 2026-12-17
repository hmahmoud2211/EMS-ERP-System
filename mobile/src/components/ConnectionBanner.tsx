import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { Pressable, View } from 'react-native';

import { ROUTES } from '@/config/routes';
import type { ConnectionNotice } from '@/hooks/useConnectionNotice';
import { createStyles, useTheme } from '@/theme';

import { AppIcon } from './AppIcon';
import { AppText } from './AppText';

export interface ConnectionBannerProps {
  notice: ConnectionNotice;
}

/**
 * At the top of every screen while the device is offline, or while changes made on it haven't
 * arrived (DESIGN_SYSTEM §9, Rule §21). With changes, it opens the list of them.
 */
export function ConnectionBanner({ notice }: ConnectionBannerProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { status } = useTheme();
  const content = (
    <>
      <AppIcon name={notice.icon} size="sm" color={status.warning.fg} />
      <AppText variant="caption" style={styles.text}>
        {notice.text}
      </AppText>
      {notice.opens && <AppIcon name="chevron-right" size="sm" color={status.warning.fg} />}
    </>
  );
  const shared = {
    accessible: true,
    accessibilityLiveRegion: 'polite',
    accessibilityLabel: notice.text,
  } as const;
  if (!notice.opens) {
    return (
      <View style={styles.banner} accessibilityRole="alert" {...shared}>
        {content}
      </View>
    );
  }
  return (
    <Pressable
      style={styles.banner}
      accessibilityRole="button"
      accessibilityHint={t('sync.banner.hint')}
      onPress={() => router.navigate(ROUTES.sync)}
      {...shared}
    >
      {content}
    </Pressable>
  );
}

const useStyles = createStyles(({ status, spacing, radius, layout }) => ({
  banner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    minHeight: layout.rowHeight.compact,
    marginHorizontal: layout.screenGutter,
    marginTop: spacing.xs,
    paddingHorizontal: spacing.lg,
    paddingVertical: spacing.sm,
    borderRadius: radius.pill,
    backgroundColor: status.warning.bg,
  },
  text: { flex: 1, color: status.warning.fg },
}));
