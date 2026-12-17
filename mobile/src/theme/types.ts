import type { TextStyle, ViewStyle } from 'react-native';

export type ThemeMode = 'light' | 'dark';
export type ThemePreference = ThemeMode | 'system';
export type Direction = 'ltr' | 'rtl';
/** The script of the interface language, which picks the font family and line heights. */
export type Script = 'latin' | 'arabic';

export type StatusTone = 'neutral' | 'info' | 'success' | 'warning' | 'danger' | 'accent';
export type TypeStyle =
  | 'metricLarge'
  | 'metric'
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
export type RadiusToken = 'none' | 'sm' | 'md' | 'lg' | 'xl' | 'xxl' | 'pill';
export type ElevationLevel = 'level0' | 'level1' | 'level2' | 'level3' | 'level4';
export type IconSizeToken = 'xs' | 'sm' | 'md' | 'lg' | 'xl' | 'xxl' | 'emptyState';
export type Breakpoint = 'phone' | 'tablet' | 'largeTablet';

export interface ColorTokens {
  background: string;
  surface: string;
  surfaceElevated: string;
  surfaceMuted: string;
  /** What a mark slides or fills along, such as behind the tabs, and the mark itself. */
  track: string;
  thumb: string;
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
  /** Text and icons. */
  fg: string;
  bg: string;
  border: string;
  /** Dots, bars, and other filled shapes; never text. */
  solid: string;
}

export type GlassLevel = 'subtle' | 'regular' | 'strong';

/** Frosted glass (DESIGN_SYSTEM §11), drawn only by `GlassSurface`. */
export interface GlassTokens {
  /** Over the blur; the stronger, the more readable. */
  fill: Record<GlassLevel, string>;
  /** Instead of the blur, where there is none. */
  solid: string;
  /** Behind the chosen element on glass, such as the active tab. */
  selected: string;
  border: string;
  /** The light along the top edge, from top to bottom. */
  highlight: readonly [string, string];
  /** `BlurView`'s intensity, 1 to 100. */
  blur: Record<GlassLevel, number>;
  /** A `boxShadow`. */
  shadow: string;
}

/** The overview card's gradient and what is drawn on it. */
export interface HeroTokens {
  colors: readonly [string, string];
  text: string;
  textMuted: string;
  /** Behind a figure or an icon on the gradient. */
  fill: string;
  border: string;
  /** The unfilled part of a ring or bar on the gradient. */
  track: string;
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
  /** Reanimated's springs: `gentle` for sheets, `snappy` for indicators and presses. */
  spring: Record<'gentle' | 'snappy', { damping: number; stiffness: number; mass: number }>;
}

export interface LayoutTokens {
  screenGutter: number;
  maxFormWidth: number;
  minTouchTarget: number;
  /** Fields and buttons, a little taller than the smallest target. */
  controlHeight: number;
  /** A `FloatingActionButton`. */
  fab: number;
  /** A `ProgressRing`, and the room a `BarChart`'s bars and labels have. */
  ring: { size: number; stroke: number };
  chartHeight: number;
  /** One column of a `Board`: a phone shows a part of the next one beside it. */
  boardColumn: number;
  /** The floating navigation: its height, its distance from the edges, and its widest. */
  navBar: { height: number; margin: number; maxWidth: number; action: number };
  /** The smallest window width (dp) of each breakpoint above `phone`. */
  breakpoints: Record<Exclude<Breakpoint, 'phone'>, number>;
  /** `fixed` only for large titles that share one line. */
  maxFontScale: { default: number; dense: number; fixed: number };
  /** Border widths: `thin` for fields, outlined buttons, and cards; `focus` for the focus ring. */
  borderWidth: { thin: number; focus: number };
  /** List-row minimum heights (DESIGN_SYSTEM §9): one line, two lines, dense tables. */
  rowHeight: { default: number; twoLine: number; compact: number };
  /** How faded a pressed or disabled control is. */
  opacity: { pressed: number; disabled: number };
  /** How small a pressed card or button gets. */
  pressedScale: number;
}

export interface Theme extends ModeTokens {
  mode: ThemeMode;
  direction: Direction;
  script: Script;
  typography: Record<TypeStyle, TextStyle>;
  spacing: Record<SpaceToken, number>;
  radius: Record<RadiusToken, number>;
  elevation: Record<ElevationLevel, ViewStyle>;
  glass: GlassTokens;
  /** The gradient behind every screen, as a `backgroundImage`. */
  backdrop: string;
  hero: HeroTokens;
  /** A soft ring around a focused field, as a `boxShadow`. */
  focusHalo: string;
  iconSize: Record<IconSizeToken, number>;
  motion: MotionTokens;
  layout: LayoutTokens;
}
