import type { ReactNode } from 'react';
import { View } from 'react-native';

import { NOT_AVAILABLE } from '@/localization';
import { createStyles } from '@/theme';

import { AppText } from './AppText';
import { LtrText } from './LtrText';

export interface DetailRowProps {
  /** Translated. */
  label: string;
  /** Formatted already. A missing value shows "—", never a false zero. */
  value?: string | null;
  /** For emails, codes, and numbers (DESIGN_SYSTEM §7). */
  ltr?: boolean;
  /** Instead of `value`, such as a StatusBadge. */
  children?: ReactNode;
}

/** One labelled value on a detail screen, read out as "label, value": side by side, or the value
 * on the next line when it is too long for that. */
export function DetailRow({ label, value, ltr = false, children }: DetailRowProps) {
  const styles = useStyles();
  const shown = value === undefined || value === null || value === '' ? NOT_AVAILABLE : value;
  return (
    <View style={styles.row} accessible={children === undefined}>
      <AppText variant="caption" tone="secondary">
        {label}
      </AppText>
      {children ??
        (ltr && shown !== NOT_AVAILABLE ? <LtrText>{shown}</LtrText> : <AppText>{shown}</AppText>)}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  row: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    justifyContent: 'space-between',
    columnGap: spacing.lg,
    rowGap: spacing.xxs,
  },
}));
