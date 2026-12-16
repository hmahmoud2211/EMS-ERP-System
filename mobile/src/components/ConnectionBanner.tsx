import { router } from 'expo-router';
import type { TFunction } from 'i18next';
import { useTranslation } from 'react-i18next';
import { Pressable, View } from 'react-native';

import { useIsOnline } from '@/api/onlineStatus';
import { ROUTES } from '@/config/routes';
import { type SyncStatus, useSyncStatus } from '@/offline';
import { createStyles, useTheme } from '@/theme';

import { AppIcon, type AppIconName } from './AppIcon';
import { AppText } from './AppText';

interface Banner {
  text: string;
  icon: AppIconName;
  /** There are changes to look at. */
  opens: boolean;
}

function bannerOf(online: boolean, sync: SyncStatus, t: TFunction): Banner | null {
  if (sync.attention > 0) {
    const text = t('sync.banner.attention', { count: sync.attention });
    return { text, icon: 'sync-alert', opens: true };
  }
  if (sync.waiting > 0) {
    const count = sync.waiting;
    return online
      ? { text: t('sync.banner.waiting', { count }), icon: 'sync', opens: true }
      : { text: t('sync.banner.offline', { count }), icon: 'cloud-off-outline', opens: true };
  }
  if (online) return null;
  return { text: t('states.offlineBanner'), icon: 'cloud-off-outline', opens: false };
}

/**
 * At the top of every screen while the device is offline, or while changes made on it haven't
 * arrived (DESIGN_SYSTEM §9, Rule §21). With changes, it opens the list of them.
 */
export function ConnectionBanner() {
  const { t } = useTranslation();
  const styles = useStyles();
  const { status } = useTheme();
  const banner = bannerOf(useIsOnline(), useSyncStatus(), t);
  if (!banner) return null;
  const content = (
    <>
      <AppIcon name={banner.icon} size="sm" color={status.warning.fg} />
      <AppText variant="caption" style={styles.text}>
        {banner.text}
      </AppText>
      {banner.opens && <AppIcon name="chevron-right" size="sm" color={status.warning.fg} />}
    </>
  );
  const shared = {
    accessible: true,
    accessibilityLiveRegion: 'polite',
    accessibilityLabel: banner.text,
  } as const;
  if (!banner.opens) {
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

const useStyles = createStyles(({ status, spacing, layout }) => ({
  banner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    minHeight: layout.rowHeight.compact,
    paddingHorizontal: layout.screenGutter,
    paddingVertical: spacing.sm,
    backgroundColor: status.warning.bg,
  },
  text: { flex: 1, color: status.warning.fg },
}));
