import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { createStyles, type StatusTone, type ToneColors, useTheme } from '@/theme';

import { AppIcon, type AppIconName } from './AppIcon';
import { AppText } from './AppText';

export interface StatusBadgeProps {
  /** Translated, such as "Active". */
  label: string;
  tone?: StatusTone;
  icon?: AppIconName;
}

/** A status as a tone, a label, and an optional icon: never colour alone (DESIGN_SYSTEM §9). */
export function StatusBadge({ label, tone = 'neutral', icon }: StatusBadgeProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { status } = useTheme();
  return (
    <View
      style={[styles.badge, styles[tone]]}
      accessible
      accessibilityLabel={t('states.statusLabel', { label })}
    >
      {icon ? (
        <AppIcon name={icon} size="xs" color={status[tone].fg} />
      ) : (
        <View style={[styles.dot, styles[`${tone}Dot`]]} />
      )}
      <AppText variant="micro" style={styles[`${tone}Text`]}>
        {label}
      </AppText>
    </View>
  );
}

function tone({ bg, border, fg, solid }: ToneColors) {
  return [
    { backgroundColor: bg, borderColor: border },
    { color: fg },
    { backgroundColor: solid },
  ] as const;
}

const useStyles = createStyles(({ spacing, radius, layout, status }) => ({
  neutral: tone(status.neutral)[0],
  neutralText: tone(status.neutral)[1],
  neutralDot: tone(status.neutral)[2],
  info: tone(status.info)[0],
  infoText: tone(status.info)[1],
  infoDot: tone(status.info)[2],
  success: tone(status.success)[0],
  successText: tone(status.success)[1],
  successDot: tone(status.success)[2],
  warning: tone(status.warning)[0],
  warningText: tone(status.warning)[1],
  warningDot: tone(status.warning)[2],
  danger: tone(status.danger)[0],
  dangerText: tone(status.danger)[1],
  dangerDot: tone(status.danger)[2],
  accent: tone(status.accent)[0],
  accentText: tone(status.accent)[1],
  accentDot: tone(status.accent)[2],
  badge: {
    flexDirection: 'row',
    alignItems: 'center',
    alignSelf: 'flex-start',
    gap: spacing.xs,
    paddingHorizontal: spacing.sm,
    paddingVertical: spacing.xs,
    borderRadius: radius.pill,
    borderWidth: layout.borderWidth.thin,
  },
  dot: {
    width: spacing.sm - spacing.xxs,
    height: spacing.sm - spacing.xxs,
    borderRadius: radius.pill,
  },
}));
