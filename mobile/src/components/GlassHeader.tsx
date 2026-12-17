import type { ReactNode } from 'react';
import { StyleSheet, View } from 'react-native';
import Animated, {
  Extrapolation,
  interpolate,
  type SharedValue,
  useAnimatedStyle,
} from 'react-native-reanimated';

import { createStyles, useTheme } from '@/theme';

import { GlassSurface } from './GlassSurface';

export interface GlassHeaderProps {
  /** A title and its actions, in a row. */
  children: ReactNode;
  /** The status bar's height, which the glass reaches under. */
  top: number;
  /** How far the content has scrolled. */
  scrolled: SharedValue<number>;
  onHeight: (height: number) => void;
}

/**
 * The top of a tab's screen (DESIGN_SYSTEM §11): clear while the content is at its start, and
 * frosted glass once something scrolls under it. `ScreenContainer` places it.
 */
export function GlassHeader({ children, top, scrolled, onHeight }: GlassHeaderProps) {
  const styles = useStyles();
  const { spacing } = useTheme();
  const glass = useAnimatedStyle(() => ({
    opacity: interpolate(scrolled.value, [0, spacing.xl], [0, 1], Extrapolation.CLAMP),
  }));
  const clear = { paddingTop: top };
  return (
    <View
      style={[styles.header, clear]}
      onLayout={(event) => onHeight(event.nativeEvent.layout.height)}
    >
      <Animated.View style={[StyleSheet.absoluteFill, glass]} pointerEvents="none">
        <GlassSurface radius="none" level="strong" style={StyleSheet.absoluteFill} />
      </Animated.View>
      <View style={styles.row}>{children}</View>
    </View>
  );
}

const useStyles = createStyles(({ layout, spacing }) => ({
  header: { position: 'absolute', top: 0, start: 0, end: 0, zIndex: 1 },
  row: { paddingHorizontal: layout.screenGutter, paddingVertical: spacing.sm },
}));
