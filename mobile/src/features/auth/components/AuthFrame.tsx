import type { ReactNode } from 'react';
import { View } from 'react-native';

import { AppText, ScreenContainer } from '@/components';
import { createStyles } from '@/theme';

interface AuthFrameProps {
  /** Translated; the screen's heading. */
  title: string;
  /** A short line under the heading. */
  message?: string | null;
  children?: ReactNode;
}

/** The frame of the screens around sign-in: a centred, narrow column with a heading. */
export function AuthFrame({ title, message, children }: AuthFrameProps) {
  const styles = useStyles();
  return (
    <ScreenContainer scroll centered>
      <View style={styles.column}>
        <AppText variant="headline" accessibilityRole="header">
          {title}
        </AppText>
        {message && <AppText tone="secondary">{message}</AppText>}
        {children}
      </View>
    </ScreenContainer>
  );
}

const useStyles = createStyles(({ spacing, layout }) => ({
  column: { gap: spacing.lg, width: '100%', maxWidth: layout.maxFormWidth, alignSelf: 'center' },
}));
