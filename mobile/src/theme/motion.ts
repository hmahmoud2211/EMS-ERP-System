import type { MotionTokens } from './types';

/** Durations in ms and easing curves (DESIGN_SYSTEM §5). Reduced motion uses `instant` or `fast`. */
export const motion: MotionTokens = {
  duration: { instant: 0, fast: 150, normal: 220, slow: 300, deliberate: 400 },
  easing: {
    standard: [0.2, 0, 0, 1],
    decelerate: [0, 0, 0, 1],
    accelerate: [0.3, 0, 1, 1],
  },
  spring: {
    gentle: { damping: 26, stiffness: 240, mass: 0.9 },
    snappy: { damping: 24, stiffness: 340, mass: 0.8 },
  },
};
