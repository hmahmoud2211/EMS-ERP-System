import {
  createContext,
  type ReactNode,
  use,
  useCallback,
  useEffect,
  useRef,
  useState,
} from 'react';
import { AccessibilityInfo } from 'react-native';
import Animated, { FadeInUp, FadeOutUp } from 'react-native-reanimated';
import { SafeAreaView } from 'react-native-safe-area-context';

import { createStyles, useTheme } from '@/theme';
import { haptics } from '@/utils/haptics';

import { AppIcon } from './AppIcon';
import { AppText } from './AppText';
import { GlassSurface } from './GlassSurface';

// Long enough to read, short enough not to linger (DESIGN_SYSTEM §9: 3–4 s).
export const TOAST_DURATION_MS = 3_500;

const ToastContext = createContext<((message: string) => void) | null>(null);

/** Holds the one toast on screen; the app's providers mount it once. */
export function ToastProvider({ children }: { children: ReactNode }) {
  const styles = useStyles();
  const { motion, status } = useTheme();
  const [message, setMessage] = useState<string | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const show = useCallback((text: string) => {
    clearTimeout(timer.current);
    setMessage(text);
    haptics.success();
    AccessibilityInfo.announceForAccessibility(text);
    timer.current = setTimeout(() => setMessage(null), TOAST_DURATION_MS);
  }, []);
  useEffect(() => () => clearTimeout(timer.current), []);
  return (
    <ToastContext value={show}>
      {children}
      {message !== null && (
        <SafeAreaView edges={['top']} style={styles.layer} pointerEvents="box-none">
          <Animated.View
            key={message}
            entering={FadeInUp.duration(motion.duration.normal)}
            exiting={FadeOutUp.duration(motion.duration.fast)}
            accessible
            accessibilityRole="alert"
            accessibilityLabel={message}
            accessibilityLiveRegion="polite"
          >
            <GlassSurface radius="xl" level="strong" elevation="floating" style={styles.toast}>
              <AppIcon name="check-circle" size="lg" color={status.success.solid} />
              <AppText variant="label" style={styles.text}>
                {message}
              </AppText>
            </GlassSurface>
          </Animated.View>
        </SafeAreaView>
      )}
    </ToastContext>
  );
}

/**
 * Shows a short success message (DESIGN_SYSTEM §9), announced to screen readers. Never for an
 * error the user must act on: that stays on the screen.
 */
export function useToast(): (message: string) => void {
  const show = use(ToastContext);
  if (!show) throw new Error('useToast needs ToastProvider.');
  return show;
}

const useStyles = createStyles(({ spacing, layout }) => ({
  layer: { position: 'absolute', top: 0, start: 0, end: 0, alignItems: 'center' },
  toast: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    maxWidth: layout.maxFormWidth,
    minHeight: layout.controlHeight,
    marginHorizontal: layout.screenGutter,
    marginTop: spacing.sm,
    paddingHorizontal: spacing.lg,
    paddingVertical: spacing.md,
  },
  text: { flexShrink: 1 },
}));
