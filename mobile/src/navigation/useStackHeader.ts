import { useMemo } from 'react';

import { useTheme } from '@/theme';

import { useStackBase } from './useStackBase';

/**
 * The header of screens pushed above the tabs (DESIGN_SYSTEM §9): the platform's own, with its
 * back button and gesture, in the theme's colours and type. Each screen names itself through
 * `ScreenContainer`'s `title`.
 */
export function useStackHeader() {
  const { colors, typography } = useTheme();
  const base = useStackBase();
  return useMemo(
    () => ({
      ...base,
      headerShown: true,
      headerBackButtonDisplayMode: 'minimal' as const,
      headerShadowVisible: false,
      headerStyle: { backgroundColor: colors.background },
      headerTintColor: colors.primary,
      headerTitleStyle: { fontFamily: typography.subtitle.fontFamily, color: colors.textPrimary },
    }),
    [base, colors, typography],
  );
}
