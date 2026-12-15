import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { createStyles } from '@/theme';

import { AppIcon, type AppIconName } from './AppIcon';
import { AppText } from './AppText';

export interface StatCardProps {
  /** Translated: "Active users". */
  label: string;
  /** Already formatted, in the user's digits: "1,204". */
  value: string;
  icon?: AppIconName;
}

/** One figure and what it counts, read out together (DESIGN_SYSTEM §9). */
export function StatCard({ label, value, icon }: StatCardProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  return (
    <View
      style={styles.stat}
      accessible
      accessibilityLabel={t('dashboard.statLabel', { label, value })}
    >
      {icon && <AppIcon name={icon} size="sm" />}
      <AppText variant="headline">{value}</AppText>
      <AppText variant="caption" tone="secondary">
        {label}
      </AppText>
    </View>
  );
}

const useStyles = createStyles(({ colors, spacing, radius }) => ({
  stat: {
    flex: 1,
    gap: spacing.xxs,
    padding: spacing.md,
    borderRadius: radius.md,
    backgroundColor: colors.surfaceMuted,
  },
}));
