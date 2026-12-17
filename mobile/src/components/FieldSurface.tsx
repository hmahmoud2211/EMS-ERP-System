import type { ReactNode } from 'react';
import { View, type ViewProps } from 'react-native';

import { createStyles } from '@/theme';

export interface FieldSurfaceProps extends ViewProps {
  children: ReactNode;
  invalid?: boolean;
}

/** What a switch, a checkbox, or a few radio buttons stand on in a form, so that they line up with
 * the text fields around them. Its border only decorates: the control has its own. */
export function FieldSurface({ children, invalid = false, style, ...props }: FieldSurfaceProps) {
  const styles = useStyles();
  return (
    <View {...props} style={[styles.surface, invalid && styles.invalid, style]}>
      {children}
    </View>
  );
}

const useStyles = createStyles(({ colors, status, radius, layout }) => ({
  surface: {
    overflow: 'hidden',
    borderRadius: radius.md,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.border,
    backgroundColor: colors.surfaceElevated,
  },
  invalid: { borderColor: status.danger.fg },
}));
