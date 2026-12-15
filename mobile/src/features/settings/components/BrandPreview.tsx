import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppCard, AppIcon, AppText } from '@/components';
import { type Branding, createStyles, ThemePreview, useTheme } from '@/theme';

export const PREVIEW_MODES = ['light', 'dark'] as const;

/** Samples in the theme around it: the main colour on a link, the accent on an icon. */
function BrandSample({ title }: { title: string }) {
  const { t } = useTranslation();
  const { colors } = useTheme();
  const styles = useStyles();
  return (
    <AppCard title={title}>
      <View style={styles.sample}>
        <AppIcon name="palette-outline" color={colors.primary} />
        <AppText tone="link">{t('settings.branding.sampleLink')}</AppText>
      </View>
      <View style={styles.sample}>
        <AppIcon name="palette-outline" color={colors.secondary} />
        <AppText>{t('settings.branding.sampleAccent')}</AppText>
      </View>
    </AppCard>
  );
}

/**
 * The colours as the app would show them, in both appearances, through the same theme the app
 * uses (DESIGN_SYSTEM §6): a colour that wouldn't read shows the app's own instead.
 */
export function BrandPreview({ branding }: { branding: Branding }) {
  const { t } = useTranslation();
  const styles = useStyles();
  return (
    <View style={styles.list}>
      {PREVIEW_MODES.map((mode) => (
        <ThemePreview key={mode} mode={mode} branding={branding}>
          <BrandSample title={t(`settings.branding.${mode}`)} />
        </ThemePreview>
      ))}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  list: { gap: spacing.md },
  sample: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
}));
