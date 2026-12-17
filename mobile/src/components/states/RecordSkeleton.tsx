import { View } from 'react-native';

import { createStyles } from '@/theme';

import { AppCard } from '../AppCard';
import { SkeletonBlock } from './SkeletonBlock';
import { SkeletonLoader } from './SkeletonLoader';

/** Placeholder cards in the shape of a record's details, while it loads (`QueryState`). */
export function RecordSkeleton() {
  const styles = useStyles();
  return (
    <SkeletonLoader>
      <View style={styles.cards}>
        <AppCard>
          <SkeletonBlock shape="metric" width="wide" />
          <SkeletonBlock width="half" />
        </AppCard>
        <AppCard>
          {(['short', 'wide', 'short', 'half', 'short', 'wide'] as const).map((width, index) => (
            <SkeletonBlock key={index} width={width} />
          ))}
        </AppCard>
      </View>
    </SkeletonLoader>
  );
}

const useStyles = createStyles(({ spacing }) => ({ cards: { gap: spacing.lg } }));
