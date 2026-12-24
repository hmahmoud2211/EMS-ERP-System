import { fireEvent, screen } from '@testing-library/react-native';
import { useState } from 'react';
import { View, type ViewProps } from 'react-native';

interface Permission {
  status: 'granted' | 'denied' | 'undetermined';
  granted: boolean;
  canAskAgain: boolean;
}

export const ALLOWED: Permission = { status: 'granted', granted: true, canAskAgain: true };
export const NOT_ASKED: Permission = { status: 'undetermined', granted: false, canAskAgain: true };
export const REFUSED: Permission = { status: 'denied', granted: false, canAskAgain: true };
export const BLOCKED: Permission = { status: 'denied', granted: false, canAskAgain: false };

const device = { now: ALLOWED, answer: ALLOWED, asked: 0 };

/** What the device says about the camera, and what the user answers when it asks. */
export function setCamera(now: Permission = ALLOWED, answer: Permission = now) {
  Object.assign(device, { now, answer, asked: 0 });
}
/** How often the system asked the user. */
export const timesAsked = () => device.asked;

/** `expo-camera`'s own hook, over the fake device. */
export function useCameraPermissions() {
  const [permission, setPermission] = useState(device.now);
  const [ask] = useState(() => () => {
    device.asked += 1;
    device.now = device.answer;
    setPermission(device.now);
    return Promise.resolve(device.now);
  });
  const [check] = useState(() => () => {
    setPermission(device.now);
    return Promise.resolve(device.now);
  });
  return [permission, ask, check] as const;
}

export function CameraView(props: ViewProps) {
  return <View {...props} />;
}

const HINT = 'Hold the camera over the barcode.';
export const camera = () => screen.queryByLabelText(HINT);

/** Holds a barcode in front of the camera. */
export async function scan(data: string) {
  await fireEvent(await screen.findByLabelText(HINT), 'barcodeScanned', { type: 'ean13', data });
}
