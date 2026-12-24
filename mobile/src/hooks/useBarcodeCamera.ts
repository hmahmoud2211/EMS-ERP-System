import { useCameraPermissions } from 'expo-camera';
import { useEffect, useState } from 'react';
import { AppState, Linking } from 'react-native';

import { isBarcode } from '@/validation/codes';

/** `ask`: refused, but the system asks again. `blocked`: only its settings change it now. */
export type CameraStatus = 'checking' | 'ask' | 'blocked' | 'broken' | 'ready';

/**
 * The camera while it reads barcodes. Opening a scanner is asking for the camera, so the system's
 * own question comes at once, the first time. `onScanned` gets only what can be a product's barcode.
 */
export function useBarcodeCamera(onScanned: (code: string) => void) {
  const [permission, request, check] = useCameraPermissions();
  const [broken, setBroken] = useState(false);
  const [torch, setTorch] = useState(false);
  const [unreadable, setUnreadable] = useState(false);
  const undetermined = permission?.status === 'undetermined';
  useEffect(() => {
    if (undetermined) void request();
  }, [undetermined, request]);
  // Whoever allowed it in the settings comes back to a camera that works.
  useEffect(() => {
    const subscription = AppState.addEventListener('change', (state) => {
      if (state === 'active') void check();
    });
    return () => subscription.remove();
  }, [check]);
  const status = (): CameraStatus => {
    if (!permission || undetermined) return 'checking';
    if (!permission.granted) return permission.canAskAgain ? 'ask' : 'blocked';
    return broken ? 'broken' : 'ready';
  };
  return {
    status: status(),
    allow: () => void request(),
    openSettings: () => void Linking.openSettings(),
    onBroken: () => setBroken(true),
    torch,
    toggleTorch: () => setTorch((on) => !on),
    unreadable,
    read: (data: string) => {
      const code = data.trim();
      setUnreadable(!isBarcode(code));
      if (isBarcode(code)) onScanned(code);
    },
  };
}
