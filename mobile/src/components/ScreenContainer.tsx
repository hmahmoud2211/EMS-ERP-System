import type { ReactNode } from 'react';
import { KeyboardAvoidingView, Platform, ScrollView, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { createStyles } from '@/theme';

import { OfflineBanner } from './OfflineBanner';

export interface ScreenContainerProps {
  children: ReactNode;
  /** Scrolls the content; forms and long details need it. */
  scroll?: boolean;
  /** Centers the content, for sign-in and for full-screen states. */
  centered?: boolean;
  /** A tab's screen: the tab bar already keeps clear of the bottom edge. */
  inTabs?: boolean;
  /** Stays under the content and above the keyboard, such as an `ActionBar`. */
  footer?: ReactNode;
}

const ALL_EDGES = ['top', 'bottom', 'left', 'right'] as const;
const TAB_EDGES = ['top', 'left', 'right'] as const;

/**
 * The frame of every screen (DESIGN_SYSTEM §9): safe areas, background, gutter, keyboard, and
 * the offline banner.
 */
export function ScreenContainer({
  children,
  scroll = false,
  centered = false,
  inTabs = false,
  footer,
}: ScreenContainerProps) {
  const styles = useStyles();
  const content = centered ? [styles.content, styles.centered] : styles.content;
  return (
    <SafeAreaView style={styles.safe} edges={inTabs ? TAB_EDGES : ALL_EDGES}>
      <KeyboardAvoidingView
        style={styles.fill}
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      >
        <OfflineBanner />
        {scroll ? (
          <ScrollView contentContainerStyle={content} keyboardShouldPersistTaps="handled">
            {children}
          </ScrollView>
        ) : (
          <View style={[styles.fill, content]}>{children}</View>
        )}
        {footer}
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const useStyles = createStyles(({ colors, spacing, layout }) => ({
  safe: { flex: 1, backgroundColor: colors.background },
  fill: { flex: 1 },
  content: { flexGrow: 1, padding: layout.screenGutter, gap: spacing.lg },
  centered: { justifyContent: 'center' },
}));
