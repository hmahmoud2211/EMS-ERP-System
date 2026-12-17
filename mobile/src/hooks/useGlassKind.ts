import { isLiquidGlassAvailable } from 'expo-glass-effect';
import { createContext, type ComponentRef, type RefObject, use } from 'react';
import { Platform, type View } from 'react-native';

import { useReduceTransparency } from './useReduceTransparency';

/** How a device draws glass (DESIGN_SYSTEM §11), from the best to what always works. */
export type GlassKind = 'liquid' | 'blur' | 'solid';

// Blurring what moves is smooth on Android from 12 on (expo-blur's `dimezisBlurViewSdk31Plus`).
const ANDROID_BLUR_FROM = 31;

export type BlurTarget = RefObject<ComponentRef<typeof View> | null>;

/** Android blurs a view it is told of, not whatever is behind: the one under the glass. */
export const BlurTargetContext = createContext<BlurTarget | null>(null);

/**
 * Liquid Glass on iOS 26 and later, a blur on older ones and on newer Androids, and a nearly opaque
 * surface elsewhere or when the user asked for less transparency.
 */
export function useGlassKind(): { kind: GlassKind; target: BlurTarget | null } {
  const target = use(BlurTargetContext);
  const reduced = useReduceTransparency();
  if (reduced) return { kind: 'solid', target: null };
  if (Platform.OS === 'ios') return { kind: isLiquidGlassAvailable() ? 'liquid' : 'blur', target };
  const blurs = target !== null && Number(Platform.Version) >= ANDROID_BLUR_FROM;
  return { kind: blurs ? 'blur' : 'solid', target };
}
