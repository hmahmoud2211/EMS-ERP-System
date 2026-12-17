import { View } from 'react-native';

import { createStyles, useTheme } from '@/theme';

import { AppButton } from '../AppButton';
import { AppIcon, type AppIconName } from '../AppIcon';
import { AppText } from '../AppText';

export interface StateMessageProps {
  icon: AppIconName;
  title: string;
  message?: string;
  /** One permission-aware action, such as Retry. */
  action?: { label: string; onPress: () => void };
  /** A small line for support, such as "Reference: …", already translated. */
  footnote?: string;
}

/** The shared layout of the empty, error, and access states (DESIGN_SYSTEM §9). */
export function StateMessage({ icon, title, message, action, footnote }: StateMessageProps) {
  const styles = useStyles();
  const { colors } = useTheme();
  return (
    <View style={styles.container} accessibilityRole="summary">
      <View style={styles.halo}>
        <View style={styles.disc}>
          <AppIcon name={icon} size="xl" color={colors.primary} />
        </View>
      </View>
      <AppText variant="title" align="center" accessibilityRole="header">
        {title}
      </AppText>
      {message && (
        <AppText tone="secondary" align="center">
          {message}
        </AppText>
      )}
      {action && <AppButton label={action.label} onPress={action.onPress} variant="secondary" />}
      {footnote && (
        <AppText variant="caption" tone="secondary" align="center" selectable>
          {footnote}
        </AppText>
      )}
    </View>
  );
}

const useStyles = createStyles(({ colors, glass, spacing, radius, iconSize }) => ({
  container: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    gap: spacing.md,
    paddingVertical: spacing.xxl,
  },
  halo: { padding: spacing.md, borderRadius: radius.pill, backgroundColor: glass.selected },
  disc: {
    width: iconSize.emptyState,
    height: iconSize.emptyState,
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: radius.pill,
    backgroundColor: colors.surfaceElevated,
  },
}));
