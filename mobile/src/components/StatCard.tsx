import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { createStyles } from '@/theme';

import type { AppIconName } from './AppIcon';
import { AppText } from './AppText';
import { IconTile } from './IconTile';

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
      {icon && <IconTile icon={icon} />}
      <AppText variant="metric">{value}</AppText>
      <AppText variant="caption" tone="secondary">
        {label}
      </AppText>
    </View>
  );
}

const useStyles = createStyles(({ colors, spacing, radius }) => ({
  stat: {
    flex: 1,
    gap: spacing.xs,
    padding: spacing.md,
    borderRadius: radius.md,
    backgroundColor: colors.surfaceMuted,
  },
}));
