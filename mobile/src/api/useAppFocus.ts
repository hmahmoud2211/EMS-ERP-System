import { focusManager } from '@tanstack/react-query';
import { useEffect } from 'react';
import { AppState, type AppStateStatus } from 'react-native';

function onChange(status: AppStateStatus): void {
  focusManager.setFocused(status === 'active');
}

/** Stale queries refetch when the app returns to the foreground. */
export function useAppFocus(): void {
  useEffect(() => {
    const subscription = AppState.addEventListener('change', onChange);
    return () => subscription.remove();
  }, []);
}
