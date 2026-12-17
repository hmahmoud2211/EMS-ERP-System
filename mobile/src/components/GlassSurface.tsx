import { BlurView } from 'expo-blur';
import { GlassView } from 'expo-glass-effect';
import { LinearGradient } from 'expo-linear-gradient';
import { StyleSheet, View, type ViewProps } from 'react-native';

import { useGlassKind } from '@/hooks/useGlassKind';
import {
  createStyles,
  type GlassLevel,
  type RadiusToken,
  type SpaceToken,
  useTheme,
} from '@/theme';

export interface GlassSurfaceProps extends ViewProps {
  /** How much shows through: `strong` is the most readable. */
  level?: GlassLevel;
  /** The blur, 1 to 100, instead of the level's. */
  intensity?: number;
  /** How opaque the layer over the blur is, 0 to 1. */
  opacity?: number;
  radius?: RadiusToken;
  /** A wash of the brand colour, for a chosen or an emphasized surface. */
  tint?: 'none' | 'primary';
  /** Floats above the content, with a soft shadow. */
  elevation?: 'none' | 'floating';
  padding?: SpaceToken;
  /**
   * Blurs what moves behind it. Each one costs a pass over the screen every frame, so only what
   * floats does it (Rule §20); a card on the still backdrop looks the same without.
   */
  live?: boolean;
  /** From edge to edge, such as a header: a plain blur with a line under it. Liquid Glass and its
   * shine are for shapes that float. */
  bar?: boolean;
}

/**
 * Frosted glass (DESIGN_SYSTEM §11), the only component that draws it: Liquid Glass, a blur, or a
 * nearly opaque surface, whichever the device does well. Text on it is the theme's, so it reads on
 * all three.
 */
export function GlassSurface({
  level = 'regular',
  intensity,
  opacity = 1,
  radius = 'lg',
  tint = 'none',
  elevation = 'none',
  padding = 'none',
  live = true,
  bar = false,
  style,
  children,
  ...props
}: GlassSurfaceProps) {
  const styles = useStyles();
  const { mode, glass, radius: radii, spacing } = useTheme();
  const { kind: best, target } = useGlassKind();
  const kind = bar && best === 'liquid' ? 'blur' : best;
  const corners = { borderRadius: radii[radius] };
  const box = { ...corners, padding: spacing[padding] };
  const fill = {
    backgroundColor: live && kind === 'solid' ? glass.solid : glass.fill[level],
    opacity,
  };
  return (
    <View {...props} style={[box, elevation === 'floating' && styles.floating, style]}>
      <View style={[StyleSheet.absoluteFill, styles.clip, corners]} pointerEvents="none">
        {live && kind === 'liquid' && (
          <GlassView style={[StyleSheet.absoluteFill, corners]} colorScheme={mode} />
        )}
        {live && kind === 'blur' && (
          <BlurView
            style={StyleSheet.absoluteFill}
            tint={mode}
            intensity={intensity ?? glass.blur[level]}
            blurMethod="dimezisBlurViewSdk31Plus"
            blurTarget={target ?? undefined}
          />
        )}
        <View style={[StyleSheet.absoluteFill, fill]} />
        {tint === 'primary' && <View style={[StyleSheet.absoluteFill, styles.primary]} />}
        {!bar && <LinearGradient colors={glass.highlight} style={StyleSheet.absoluteFill} />}
        <View style={[StyleSheet.absoluteFill, bar ? styles.line : styles.edge, corners]} />
      </View>
      {children}
    </View>
  );
}

const useStyles = createStyles(({ colors, glass, layout }) => ({
  floating: { boxShadow: glass.shadow },
  clip: { overflow: 'hidden' },
  primary: { backgroundColor: glass.selected },
  edge: { borderWidth: layout.borderWidth.thin, borderColor: glass.border },
  line: { borderBottomWidth: StyleSheet.hairlineWidth, borderColor: colors.border },
}));
