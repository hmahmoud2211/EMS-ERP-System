import { View } from 'react-native';

import { createStyles, useTheme } from '@/theme';

import { AppIcon } from './AppIcon';
import { AppText } from './AppText';

export interface FormErrorMessageProps {
  /** Already translated: from the form's schema, the API, or `apiErrorMessage`. */
  message: string;
}

/** An error under a field or above a form's button, announced when it appears (DESIGN_SYSTEM §8). */
export function FormErrorMessage({ message }: FormErrorMessageProps) {
  const styles = useStyles();
  const { status } = useTheme();
  return (
    <View
      style={styles.row}
      accessible
      // The message alone: the icon's glyph means nothing read out.
      accessibilityLabel={message}
      accessibilityRole="alert"
      accessibilityLiveRegion="polite"
    >
      <AppIcon name="alert-circle-outline" size="sm" color={status.danger.fg} />
      <AppText variant="caption" tone="danger" style={styles.text}>
        {message}
      </AppText>
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.xs },
  text: { flexShrink: 1 },
}));
