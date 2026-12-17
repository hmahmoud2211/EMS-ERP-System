import { useEffect, useState } from 'react';
import { Keyboard, Platform } from 'react-native';

// iOS says so as the keyboard starts to move; Android only once it is there.
const [SHOWS, HIDES] =
  Platform.OS === 'ios'
    ? (['keyboardWillShow', 'keyboardWillHide'] as const)
    : (['keyboardDidShow', 'keyboardDidHide'] as const);

/** Whether the keyboard covers the bottom of the screen. */
export function useKeyboardShown(): boolean {
  const [shown, setShown] = useState(false);
  useEffect(() => {
    const listeners = [
      Keyboard.addListener(SHOWS, () => setShown(true)),
      Keyboard.addListener(HIDES, () => setShown(false)),
    ];
    return () => listeners.forEach((listener) => listener.remove());
  }, []);
  return shown;
}
