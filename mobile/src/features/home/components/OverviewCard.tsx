import { View } from 'react-native';

import { AppText, HeroCard, HeroMessage, HeroTile } from '@/components';
import { TodayPanel } from '@/features/attendance';
import { createStyles } from '@/theme';

import { useOverview } from '../hooks/useOverview';

export interface OverviewCardProps {
  /** The user has days of their own at work. */
  attends: boolean;
}

/** The top of Home: the organization and the day, where the user stands at work, and the figures
 * of their role. */
export function OverviewCard({ attends }: OverviewCardProps) {
  const styles = useStyles();
  const { organization, date, tiles, problem } = useOverview();
  // Three fit in a row; four are two and two.
  const width = tiles.length % 2 === 0 ? styles.half : styles.third;
  return (
    <HeroCard>
      <View style={styles.top}>
        <AppText variant="subtitle" numberOfLines={2} style={styles.organization}>
          {organization}
        </AppText>
        <AppText variant="caption" style={styles.date}>
          {date}
        </AppText>
      </View>
      {attends && <TodayPanel />}
      {tiles.length > 0 && (
        <View style={styles.tiles}>
          {tiles.map(({ key, ...tile }) => (
            <View key={key} style={[styles.cell, width]}>
              <HeroTile {...tile} />
            </View>
          ))}
        </View>
      )}
      {problem && <HeroMessage {...problem} />}
    </HeroCard>
  );
}

const useStyles = createStyles(({ hero, spacing }) => ({
  top: { gap: spacing.xxs },
  organization: { color: hero.text },
  date: { color: hero.textMuted },
  tiles: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
  cell: { flexGrow: 1 },
  half: { flexBasis: '45%' },
  third: { flexBasis: '30%' },
}));
