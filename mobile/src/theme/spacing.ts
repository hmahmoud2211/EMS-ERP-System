import type { IconSizeToken, LayoutTokens, RadiusToken, SpaceToken } from './types';

/** The 4-pt spacing scale (DESIGN_SYSTEM §5). */
export const spacing: Record<SpaceToken, number> = {
  none: 0,
  xxs: 2,
  xs: 4,
  sm: 8,
  md: 12,
  lg: 16,
  xl: 20,
  xxl: 24,
  xxxl: 32,
  huge: 48,
};

export const radius: Record<RadiusToken, number> = {
  none: 0,
  sm: 8,
  md: 14,
  lg: 20,
  xl: 24,
  xxl: 32,
  pill: 999,
};

export const iconSize: Record<IconSizeToken, number> = {
  xs: 14,
  sm: 16,
  md: 20,
  lg: 24,
  xl: 32,
  xxl: 48,
  emptyState: 64,
};

export const layout: LayoutTokens = {
  screenGutter: spacing.lg,
  maxFormWidth: 640,
  minTouchTarget: 44,
  controlHeight: 50,
  fab: 54,
  ring: { size: 84, stroke: 9 },
  chartHeight: 132,
  boardColumn: 288,
  navBar: { height: 66, margin: spacing.lg, maxWidth: 520, action: 52 },
  breakpoints: { tablet: 600, largeTablet: 900 },
  maxFontScale: { default: 1.6, dense: 1.3, fixed: 1 },
  borderWidth: { thin: 1, focus: 2 },
  rowHeight: { default: 56, twoLine: 72, compact: 44 },
  opacity: { pressed: 0.8, disabled: 0.5 },
  pressedScale: 0.97,
};
