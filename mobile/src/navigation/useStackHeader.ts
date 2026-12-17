import { isLiquidGlassAvailable } from 'expo-glass-effect';
import { useMemo } from 'react';

import { HEADER_OVER_CONTENT } from '@/hooks/useScreenFrame';
import { useTheme } from '@/theme';

import { useStackBase } from './useStackBase';

/**
 * The header of screens pushed above the tabs (DESIGN_SYSTEM §9, §11): the platform's own, with its
 * back button and gesture, in the theme's colours and type. iOS blurs the content that scrolls
 * under it; Android draws it in the backdrop's first colour. Each screen names itself through
 * `ScreenContainer`'s `title`.
 */
export function useStackHeader() {
  const { mode, colors, backdrop, typography } = useTheme();
  const base = useStackBase();
  return useMemo(() => {
    const glass = {
      headerTransparent: true,
      // iOS 26 softens the content's edge under the header by itself.
      headerBlurEffect: isLiquidGlassAvailable()
        ? undefined
        : mode === 'dark'
          ? ('systemThinMaterialDark' as const)
          : ('systemThinMaterialLight' as const),
    };
    return {
      ...base,
      headerShown: true,
      headerBackButtonDisplayMode: 'minimal' as const,
      headerShadowVisible: false,
      ...(HEADER_OVER_CONTENT
        ? glass
        : { headerStyle: { backgroundColor: backdrop.colors[0] }, headerTransparent: false }),
      headerTintColor: colors.primary,
      headerTitleStyle: { fontFamily: typography.subtitle.fontFamily, color: colors.textPrimary },
    };
  }, [base, mode, colors, backdrop, typography]);
}
