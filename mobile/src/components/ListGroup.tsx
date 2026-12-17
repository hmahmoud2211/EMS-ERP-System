import { Children, Fragment, isValidElement, type ReactNode } from 'react';
import { View } from 'react-native';

import { createStyles } from '@/theme';

import { ListSeparator } from './ListSeparator';
import { SectionHeader } from './SectionHeader';

export interface ListGroupProps {
  /** Translated; read out as the group's heading. */
  title?: string;
  /** `ListItem`s, with a separator between each; empty slots (`false`, `null`) are skipped. */
  children: ReactNode;
}

/**
 * Rows grouped on one raised surface, as in a settings menu (DESIGN_SYSTEM §9). A group with no
 * rows draws nothing, its heading included.
 */
export function ListGroup({ title, children }: ListGroupProps) {
  const styles = useStyles();
  const rows = Children.toArray(children).filter(isValidElement);
  if (rows.length === 0) return null;
  return (
    <View style={styles.group}>
      {title ? <SectionHeader title={title} /> : null}
      <View style={styles.surface}>
        <View style={styles.clip}>
          {rows.map((row, index) => (
            <Fragment key={row.key ?? index}>
              {index > 0 && <ListSeparator />}
              {row}
            </Fragment>
          ))}
        </View>
      </View>
    </View>
  );
}

// The shadow sits on the outer view: clipping the rows to the corners would cut it off on iOS.
const useStyles = createStyles(({ colors, spacing, radius, layout, elevation }) => ({
  group: { gap: spacing.sm },
  surface: {
    borderRadius: radius.lg,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.border,
    backgroundColor: colors.surfaceElevated,
    ...elevation.level1,
  },
  clip: { borderRadius: radius.lg, overflow: 'hidden' },
}));
