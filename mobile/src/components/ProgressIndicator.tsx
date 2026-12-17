import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { AccessibilityInfo, View } from 'react-native';

import { createStyles } from '@/theme';

import { AppText } from './AppText';

export interface ProgressIndicatorProps {
  /** Counted from 1. */
  step: number;
  count: number;
  /** Translated: what the step is about. */
  title: string;
}

/** Where a form in steps stands: "Step 2 of 4: Contract", over a bar with a part for each step
 * (DESIGN_SYSTEM §9). Screen readers hear it when the step changes. */
export function ProgressIndicator({ step, count, title }: ProgressIndicatorProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const label = t('forms.step', { step, count, title });
  useEffect(() => AccessibilityInfo.announceForAccessibility(label), [label]);
  return (
    <View
      style={styles.progress}
      accessible
      accessibilityRole="progressbar"
      accessibilityLabel={label}
      accessibilityValue={{ min: 1, max: count, now: step }}
    >
      <AppText variant="subtitle">{label}</AppText>
      <View style={styles.bar}>
        {Array.from({ length: count }, (_, index) => (
          <View key={index} style={[styles.part, index < step && styles.reached]} />
        ))}
      </View>
    </View>
  );
}

const useStyles = createStyles(({ colors, spacing, radius }) => ({
  progress: { gap: spacing.sm },
  bar: { flexDirection: 'row', gap: spacing.xs },
  part: {
    flex: 1,
    height: spacing.sm - spacing.xxs,
    borderRadius: radius.pill,
    backgroundColor: colors.surfaceMuted,
  },
  reached: { backgroundColor: colors.primary },
}));
