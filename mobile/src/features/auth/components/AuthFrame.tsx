import type { ReactNode } from 'react';
import { View } from 'react-native';

import { AppCard, type AppIconName, AppText, ScreenContainer } from '@/components';
import { createStyles } from '@/theme';

import { AuthMark } from './AuthMark';

interface AuthFrameProps {
  /** Says what this step is about, in the mark above the heading. */
  icon: AppIconName;
  /** Translated; the screen's heading. */
  title: string;
  /** A short line under the heading. */
  message?: string | null;
  /** The fields and the main button, on a card. */
  children?: ReactNode;
  /** The other ways on, under the card. */
  footer?: ReactNode;
}

/** The frame of the screens around sign-in: a mark, a heading, and a card, in a narrow column. */
export function AuthFrame({ icon, title, message, children, footer }: AuthFrameProps) {
  const styles = useStyles();
  return (
    <ScreenContainer scroll centered>
      <View style={styles.column}>
        <View style={styles.heading}>
          <AuthMark icon={icon} />
          <AppText variant="headline" align="center" accessibilityRole="header">
            {title}
          </AppText>
          {message && (
            <AppText tone="secondary" align="center">
              {message}
            </AppText>
          )}
        </View>
        {children && (
          <AppCard>
            <View style={styles.fields}>{children}</View>
          </AppCard>
        )}
        {footer && <View style={styles.footer}>{footer}</View>}
      </View>
    </ScreenContainer>
  );
}

const useStyles = createStyles(({ spacing, layout }) => ({
  column: { gap: spacing.xl, width: '100%', maxWidth: layout.maxFormWidth, alignSelf: 'center' },
  heading: { alignItems: 'center', gap: spacing.md },
  fields: { gap: spacing.lg, paddingVertical: spacing.xs },
  footer: { gap: spacing.xs },
}));
