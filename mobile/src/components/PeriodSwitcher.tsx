import { View } from 'react-native';

import { createStyles } from '@/theme';

import { AppText } from './AppText';
import { IconButton } from './IconButton';

export interface PeriodSwitcherProps {
  /** The period shown, formatted already: "December 2026". */
  title: string;
  /** Translated: "Previous month". */
  previousLabel: string;
  nextLabel: string;
  onPrevious: () => void;
  /** None at the last period there is, such as today. */
  onNext?: () => void;
  /** Without a surface of its own, on a card. */
  plain?: boolean;
}

/** A month, a week, or a day, with the arrows to the one before and after. */
export function PeriodSwitcher({
  title,
  previousLabel,
  nextLabel,
  onPrevious,
  onNext,
  plain = false,
}: PeriodSwitcherProps) {
  const styles = useStyles();
  return (
    <View style={[styles.row, !plain && styles.surface]}>
      <IconButton icon="chevron-left" label={previousLabel} onPress={onPrevious} />
      <AppText
        variant="subtitle"
        align="center"
        accessibilityRole="header"
        accessibilityLiveRegion="polite"
        style={styles.title}
      >
        {title}
      </AppText>
      <IconButton
        icon="chevron-right"
        label={nextLabel}
        onPress={() => onNext?.()}
        disabled={!onNext}
      />
    </View>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout }) => ({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.xxs,
  },
  surface: {
    padding: spacing.xs,
    borderRadius: radius.pill,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.border,
    backgroundColor: colors.surfaceElevated,
  },
  title: { flex: 1 },
}));
