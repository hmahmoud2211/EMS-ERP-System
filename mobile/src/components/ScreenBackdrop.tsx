import { LinearGradient } from 'expo-linear-gradient';
import { StyleSheet } from 'react-native';

import { useTheme } from '@/theme';

const FROM = { x: 0, y: 0 };
const TO = { x: 0.5, y: 1 };

/**
 * The soft light behind a screen (DESIGN_SYSTEM §11): a still gradient, so glass has something to
 * show through and costs nothing while the content scrolls.
 */
export function ScreenBackdrop() {
  const { backdrop } = useTheme();
  return (
    <LinearGradient
      colors={backdrop.colors}
      locations={backdrop.locations}
      start={FROM}
      end={TO}
      style={StyleSheet.absoluteFill}
      pointerEvents="none"
    />
  );
}
