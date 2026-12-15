import type { TextStyle, ViewStyle } from 'react-native';

export type ThemeMode = 'light' | 'dark';
export type ThemePreference = ThemeMode | 'system';
export type Direction = 'ltr' | 'rtl';
/** The script of the interface language, which picks the font family and line heights. */
export type Script = 'latin' | 'arabic';

export type StatusTone = 'neutral' | 'info' | 'success' | 'warning' | 'danger' | 'accent';
export type TypeStyle =
  | 'display'
  | 'headline'
  | 'title'
  | 'subtitle'
  | 'body'
  | 'bodyStrong'
  | 'label'
  | 'caption'
  | 'micro';
export type SpaceToken =
  'none' | 'xxs' | 'xs' | 'sm' | 'md' | 'lg' | 'xl' | 'xxl' | 'xxxl' | 'huge';
export type RadiusToken = 'none' | 'sm' | 'md' | 'lg' | 'xl' | 'pill';
export type ElevationLevel = 'level0' | 'level1' | 'level2' | 'level3' | 'level4';
export type IconSizeToken = 'xs' | 'sm' | 'md' | 'lg' | 'xl' | 'xxl' | 'emptyState';
export type Breakpoint = 'phone' | 'tablet' | 'largeTablet';

export interface ColorTokens {
  background: string;
  surface: string;
  surfaceElevated: string;
  surfaceMuted: string;
  border: string;
  borderStrong: string;
  textPrimary: string;
  textSecondary: string;
  textDisabled: string;
  textInverse: string;
  primary: string;
  onPrimary: string;
  primaryMuted: string;
  secondary: string;
  focusRing: string;
  overlay: string;
}

export interface ToneColors {
  fg: string;
  bg: string;
  border: string;
}

/** Everything a mode defines: the semantic colours, the status tones, and the chart series. */
export interface ModeTokens {
  colors: ColorTokens;
  status: Record<StatusTone, ToneColors>;
  chart: readonly string[];
}

export interface MotionTokens {
  duration: Record<'instant' | 'fast' | 'normal' | 'slow' | 'deliberate', number>;
  easing: Record<
    'standard' | 'decelerate' | 'accelerate',
    readonly [number, number, number, number]
  >;
}

export interface LayoutTokens {
  screenGutter: number;
  maxFormWidth: number;
  minTouchTarget: number;
  /** The smallest window width (dp) of each breakpoint above `phone`. */
  breakpoints: Record<Exclude<Breakpoint, 'phone'>, number>;
  maxFontScale: { default: number; dense: number };
  /** Border widths: `thin` for fields, outlined buttons, and cards; `focus` for the focus ring. */
  borderWidth: { thin: number; focus: number };
  /** List-row minimum heights (DESIGN_SYSTEM §9): one line, two lines, dense tables. */
  rowHeight: { default: number; twoLine: number; compact: number };
  /** How faded a pressed or disabled control is. */
  opacity: { pressed: number; disabled: number };
}

export interface Theme extends ModeTokens {
  mode: ThemeMode;
  direction: Direction;
  script: Script;
  typography: Record<TypeStyle, TextStyle>;
  spacing: Record<SpaceToken, number>;
  radius: Record<RadiusToken, number>;
  elevation: Record<ElevationLevel, ViewStyle>;
  iconSize: Record<IconSizeToken, number>;
  motion: MotionTokens;
  layout: LayoutTokens;
}
