import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { useIsOnline } from '@/api/onlineStatus';
import { createStyles, useTheme } from '@/theme';

import { AppIcon } from './AppIcon';
import { AppText } from './AppText';

/** Shown at the top of every screen while the device is offline (DESIGN_SYSTEM §9, Rule §19). */
export function OfflineBanner() {
  const { t } = useTranslation();
  const styles = useStyles();
  const { status } = useTheme();
  const online = useIsOnline();
  if (online) return null;
  return (
    <View
      style={styles.banner}
      accessible
      accessibilityRole="alert"
      accessibilityLiveRegion="polite"
      accessibilityLabel={t('states.offlineBanner')}
    >
      <AppIcon name="cloud-off-outline" size="sm" color={status.warning.fg} />
      <AppText variant="caption" style={styles.text}>
        {t('states.offlineBanner')}
      </AppText>
    </View>
  );
}

const useStyles = createStyles(({ status, spacing, layout }) => ({
  banner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    paddingHorizontal: layout.screenGutter,
    paddingVertical: spacing.sm,
    backgroundColor: status.warning.bg,
  },
  text: { flex: 1, color: status.warning.fg },
}));
