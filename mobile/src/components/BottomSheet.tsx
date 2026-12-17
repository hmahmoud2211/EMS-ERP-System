import { type ReactNode, use } from 'react';
import { useTranslation } from 'react-i18next';
import { KeyboardAvoidingView, Modal, Platform, Pressable, StyleSheet, View } from 'react-native';
import { GestureDetector, GestureHandlerRootView } from 'react-native-gesture-handler';
import Animated from 'react-native-reanimated';
import { SafeAreaInsetsContext } from 'react-native-safe-area-context';

import { RowIconContext } from '@/hooks/rowIcon';
import { NO_INSETS, ScreenInsetsContext } from '@/hooks/useScreenFrame';
import { useSheetDrag } from '@/hooks/useSheetDrag';
import { createStyles, useTheme } from '@/theme';

import { AppText } from './AppText';
import { GlassSurface } from './GlassSurface';
import { IconButton } from './IconButton';

export interface BottomSheetProps {
  visible: boolean;
  onClose: () => void;
  /** Translated; read out as the sheet's heading. */
  title: string;
  children: ReactNode;
}

/**
 * A glass sheet that floats above the bottom edge (DESIGN_SYSTEM §9, §11) for pickers, filters, and
 * short action lists. Close, pulling it down, tapping outside, the back button, the screen reader's
 * escape gesture, or a choice closes it.
 */
export function BottomSheet({ visible, onClose, title, children }: BottomSheetProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { spacing } = useTheme();
  const { drag, moving } = useSheetDrag(visible, onClose);
  const bottom = use(SafeAreaInsetsContext)?.bottom ?? 0;
  const clear = { marginBottom: Math.max(bottom, spacing.sm) };
  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onClose}>
      <GestureHandlerRootView style={styles.fill}>
        {/* A field in the sheet stays above the keyboard. */}
        <KeyboardAvoidingView
          style={styles.backdrop}
          behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        >
          <Pressable style={StyleSheet.absoluteFill} onPress={onClose} accessible={false} />
          <Animated.View
            style={[styles.sheet, clear, moving]}
            accessibilityViewIsModal
            onAccessibilityEscape={onClose}
          >
            <GlassSurface radius="xxl" level="strong" elevation="floating" style={styles.glass}>
              <GestureDetector gesture={drag}>
                <View>
                  <View style={styles.handle} />
                  <View style={styles.header}>
                    <AppText variant="title" accessibilityRole="header" style={styles.title}>
                      {title}
                    </AppText>
                    <IconButton icon="close" label={t('actions.close')} onPress={onClose} />
                  </View>
                </View>
              </GestureDetector>
              {/* Nothing of the screen behind lies over its ends. */}
              <ScreenInsetsContext value={NO_INSETS}>
                {/* Nor are its rows the records of a list that opened it. */}
                <RowIconContext value={undefined}>
                  <View style={styles.body}>{children}</View>
                </RowIconContext>
              </ScreenInsetsContext>
            </GlassSurface>
          </Animated.View>
        </KeyboardAvoidingView>
      </GestureHandlerRootView>
    </Modal>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout }) => ({
  fill: { flex: 1 },
  backdrop: { flex: 1, justifyContent: 'flex-end', backgroundColor: colors.overlay },
  sheet: {
    maxHeight: '85%',
    width: '100%',
    maxWidth: layout.maxFormWidth,
    alignSelf: 'center',
    paddingHorizontal: spacing.sm,
  },
  glass: { flexShrink: 1 },
  handle: {
    alignSelf: 'center',
    width: spacing.xxxl + spacing.xs,
    height: spacing.xs,
    marginTop: spacing.sm,
    borderRadius: radius.pill,
    backgroundColor: colors.borderStrong,
    opacity: layout.opacity.disabled,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    paddingStart: spacing.lg,
    paddingEnd: spacing.sm,
    paddingVertical: spacing.sm,
  },
  title: { flex: 1 },
  // Rows end at the sheet's round corners.
  body: {
    flexShrink: 1,
    overflow: 'hidden',
    borderBottomStartRadius: radius.xxl,
    borderBottomEndRadius: radius.xxl,
  },
}));
