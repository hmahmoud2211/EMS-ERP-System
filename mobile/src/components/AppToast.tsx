import {
  createContext,
  type ReactNode,
  use,
  useCallback,
  useEffect,
  useRef,
  useState,
} from 'react';
import { AccessibilityInfo, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { createStyles } from '@/theme';

import { AppText } from './AppText';

// Long enough to read, short enough not to linger (DESIGN_SYSTEM §9: 3–4 s).
export const TOAST_DURATION_MS = 3_500;

const ToastContext = createContext<((message: string) => void) | null>(null);

/** Holds the one toast on screen; the app's providers mount it once. */
export function ToastProvider({ children }: { children: ReactNode }) {
  const styles = useStyles();
  const [message, setMessage] = useState<string | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const show = useCallback((text: string) => {
    clearTimeout(timer.current);
    setMessage(text);
    AccessibilityInfo.announceForAccessibility(text);
    timer.current = setTimeout(() => setMessage(null), TOAST_DURATION_MS);
  }, []);
  useEffect(() => () => clearTimeout(timer.current), []);
  return (
    <ToastContext value={show}>
      {children}
      {message !== null && (
        <SafeAreaView edges={['top']} style={styles.layer} pointerEvents="box-none">
          <View
            style={styles.toast}
            accessible
            accessibilityRole="alert"
            accessibilityLabel={message}
            accessibilityLiveRegion="polite"
          >
            <AppText tone="inverse">{message}</AppText>
          </View>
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

const useStyles = createStyles(({ colors, spacing, radius, layout, elevation }) => ({
  layer: { position: 'absolute', top: 0, start: 0, end: 0, alignItems: 'center' },
  toast: {
    maxWidth: layout.maxFormWidth,
    marginHorizontal: layout.screenGutter,
    marginTop: spacing.sm,
    paddingHorizontal: spacing.lg,
    paddingVertical: spacing.md,
    borderRadius: radius.md,
    backgroundColor: colors.textPrimary,
    ...elevation.level4,
  },
}));
