import { View } from 'react-native';

import { AppButton, AppCard, AppText, DetailRow, StatusBadge } from '@/components';
import { createStyles } from '@/theme';

import type { OfferCardProps } from '../hooks/useOfferCard';

/** One supplier's quotation in the comparison: its total, what stands out, and its terms. */
export function OfferCard({ name, total, badges, rows, open, select }: OfferCardProps) {
  const styles = useStyles();
  return (
    <AppCard title={name}>
      <AppText variant="title">{total}</AppText>
      {badges.length > 0 && (
        <View style={styles.badges}>
          {badges.map((badge) => (
            <StatusBadge key={badge.label} {...badge} />
          ))}
        </View>
      )}
      {rows.map((row) => (
        <DetailRow key={row.label} {...row} />
      ))}
      {select && <AppButton {...select} variant="primary" />}
      <AppButton {...open} variant="secondary" />
    </AppCard>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  badges: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
}));
