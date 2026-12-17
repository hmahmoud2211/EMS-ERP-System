import { View } from 'react-native';

import { AppText } from '@/components';
import { createStyles } from '@/theme';

import type { AttendanceDay } from '../api/attendanceApi';
import { useCheckText } from '../hooks/useCheckText';
import type { CheckState } from '../utils/checkState';

export interface CheckStatusProps {
  state: CheckState;
  /** The day they are checked in on, or else today's; null when nothing is known of it. */
  day: AttendanceDay | null;
  today: string;
}

/** Whether the user is checked in, since when, and what is planned. */
export function CheckStatus({ state, day, today }: CheckStatusProps) {
  const styles = useStyles();
  const { headline, since, outAt, plan } = useCheckText(state, day, today);
  return (
    <View style={styles.status}>
      <AppText variant="title" accessibilityLiveRegion="polite">
        {headline}
      </AppText>
      {since && <AppText>{since}</AppText>}
      {outAt && <AppText>{outAt}</AppText>}
      {plan && <AppText tone="secondary">{plan}</AppText>}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({ status: { gap: spacing.xs } }));
