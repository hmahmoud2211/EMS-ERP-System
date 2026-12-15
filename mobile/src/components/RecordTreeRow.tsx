import { useTranslation } from 'react-i18next';
import { Pressable, View } from 'react-native';

import { createStyles, useTheme } from '@/theme';

import { AppIcon } from './AppIcon';
import { RecordRow, type RecordRowProps } from './RecordRow';

export interface RecordTreeRowProps extends RecordRowProps {
  /** How deep in the outline: each level indents by one step. */
  depth: number;
  /** Shows or hides what's under the record; absent when nothing is. */
  toggle?: () => void;
  expanded: boolean;
}

/** A record in an outline (`recordTree`): its toggle beside the row, so each is its own button. */
export function RecordTreeRow({ depth, toggle, expanded, ...row }: RecordTreeRowProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { spacing } = useTheme();
  const key = expanded ? 'records.tree.collapse' : 'records.tree.expand';
  return (
    <View style={styles.row}>
      {Array.from({ length: depth }, (_, level) => (
        <View key={level} style={styles.step} />
      ))}
      {toggle ? (
        <Pressable
          onPress={toggle}
          style={styles.toggle}
          accessibilityRole="button"
          accessibilityLabel={t(key, { name: row.title })}
          accessibilityState={{ expanded }}
          hitSlop={spacing.xs}
        >
          <AppIcon name={expanded ? 'chevron-down' : 'chevron-right'} />
        </Pressable>
      ) : (
        <View style={styles.toggle} />
      )}
      <View style={styles.item}>
        <RecordRow {...row} />
      </View>
    </View>
  );
}

const useStyles = createStyles(({ spacing, layout }) => ({
  row: { flexDirection: 'row', alignItems: 'center' },
  step: { width: spacing.lg },
  toggle: {
    width: layout.minTouchTarget,
    height: layout.minTouchTarget,
    alignItems: 'center',
    justifyContent: 'center',
  },
  item: { flex: 1 },
}));
