import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppText } from '@/components';
import { createStyles } from '@/theme';

export interface LineAmountProps {
  side: 'debit' | 'credit';
  /** Formatted already, with its currency. */
  amount: string;
}

/** What a line of an entry comes to, with its side above it, at the row's end: the amounts of an
 * entry stand under each other. */
export function LineAmount({ side, amount }: LineAmountProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  return (
    <View style={styles.amount}>
      <AppText variant="caption" tone="secondary">
        {t(`finance.entries.sides.${side}`)}
      </AppText>
      <AppText variant="bodyStrong">{amount}</AppText>
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  amount: { alignItems: 'flex-end', gap: spacing.xxs },
}));
