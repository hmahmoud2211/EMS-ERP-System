import * as Haptics from 'expo-haptics';

// A device without a vibrator, or with it turned off, refuses: nothing to tell the user.
const ignore = () => undefined;

/** Short vibrations that answer a touch (DESIGN_SYSTEM §12); the device's own settings apply. */
export const haptics = {
  /** A choice moved, such as another tab. */
  select: () => void Haptics.selectionAsync().catch(ignore),
  /** Something opened, such as the quick actions. */
  open: () => void Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium).catch(ignore),
  /** What was asked for is done. */
  success: () =>
    void Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(ignore),
};
