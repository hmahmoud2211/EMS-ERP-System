import { View } from 'react-native';

import { AppText, LifecycleBadge } from '@/components';
import { createStyles } from '@/theme';

export interface EntryOutcomeProps {
  /** Formatted already; a draft has none, as its worth is known once it is posted. */
  total?: string;
  status: string;
}

/** What an entry is worth and where it stands, at the end of its row. */
export function EntryOutcome({ total, status }: EntryOutcomeProps) {
  const styles = useStyles();
  return (
    <View style={styles.outcome}>
      {total && <AppText variant="bodyStrong">{total}</AppText>}
      <LifecycleBadge status={status} />
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  outcome: { alignItems: 'flex-end', gap: spacing.xs },
}));
