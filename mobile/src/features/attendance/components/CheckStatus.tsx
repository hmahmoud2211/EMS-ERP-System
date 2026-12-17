import { View } from 'react-native';

import { AppText, ProgressRing } from '@/components';
import { createStyles } from '@/theme';

import type { AttendanceDay } from '../api/attendanceApi';
import { useCheckText } from '../hooks/useCheckText';
import type { Workday } from '../hooks/useWorkday';
import type { CheckState } from '../utils/checkState';

export interface CheckStatusProps {
  state: CheckState;
  /** The day they are checked in on, or else today's; null when nothing is known of it. */
  day: AttendanceDay | null;
  today: string;
  /** How much of it is over. */
  progress: Workday | null;
}

/** Whether the user is checked in, since when, what is planned, and how much of it is over. */
export function CheckStatus({ state, day, today, progress }: CheckStatusProps) {
  const styles = useStyles();
  const { headline, since, outAt, plan } = useCheckText(state, day, today);
  return (
    <View style={styles.status}>
      <View style={styles.words}>
        <AppText variant="title" accessibilityLiveRegion="polite">
          {headline}
        </AppText>
        {since && <AppText>{since}</AppText>}
        {outAt && <AppText>{outAt}</AppText>}
        {plan && <AppText tone="secondary">{plan}</AppText>}
        {progress && (
          <AppText variant="caption" tone="secondary">
            {progress.label}
          </AppText>
        )}
      </View>
      {progress && (
        <ProgressRing share={progress.share}>
          <AppText variant="label" maxFontSizeMultiplier={1}>
            {progress.percent}
          </AppText>
        </ProgressRing>
      )}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  status: { flexDirection: 'row', alignItems: 'center', gap: spacing.lg },
  words: { flex: 1, gap: spacing.xs },
}));
