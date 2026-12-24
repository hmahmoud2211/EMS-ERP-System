// Test-only replacements for native modules that Jest can't load.
import mockAsyncStorage from '@react-native-async-storage/async-storage/jest/async-storage-mock';

jest.mock('@react-native-async-storage/async-storage', () => mockAsyncStorage);

// iOS keeps the app's own settings, such as its language; tests keep none.
jest.mock('react-native/Libraries/Settings/NativeSettingsManager', () => ({
  __esModule: true,
  default: {
    getConstants: () => ({ settings: {} }),
    setValues: jest.fn(),
    deleteValues: jest.fn(),
  },
}));

// expo-crypto's UUIDs and random bytes come from native code; Node's Web Crypto makes them here.
jest.mock('expo-crypto', () => ({
  ...jest.requireActual<object>('expo-crypto'),
  randomUUID: () => globalThis.crypto.randomUUID(),
  getRandomBytesAsync: (count: number) =>
    Promise.resolve(globalThis.crypto.getRandomValues(new Uint8Array(count))),
}));

// The encrypted database of the device is native; Node's SQLite answers in tests, reset by
// `resetOfflineFiles` (`tests/utils/fakeSqlite.ts`).
jest.mock('expo-sqlite', () => jest.requireActual<object>('./tests/utils/fakeSqlite'));

// SecureStore lives in the device keychain; tests keep it in memory, reset by `__reset`. An item
// stored with `requireAuthentication` answers as the device's biometrics do, set by
// `__setBiometrics`: they match, the prompt is cancelled, or the enrolled ones changed.
jest.mock('expo-secure-store', () => {
  const items = new Map<string, string>();
  let biometrics: 'match' | 'cancel' | 'changed' = 'match';
  const asks = (options?: { requireAuthentication?: boolean }) =>
    options?.requireAuthentication === true;
  return {
    WHEN_UNLOCKED_THIS_DEVICE_ONLY: 'WHEN_UNLOCKED_THIS_DEVICE_ONLY',
    getItemAsync: jest.fn((key: string, options?: { requireAuthentication?: boolean }) => {
      if (asks(options) && biometrics === 'cancel') {
        return Promise.reject(new Error('User canceled the operation.'));
      }
      if (asks(options) && biometrics === 'changed') return Promise.resolve(null);
      return Promise.resolve(items.get(key) ?? null);
    }),
    // Android asks for the biometrics to write such an item too.
    setItemAsync: jest.fn(
      (key: string, value: string, options?: { requireAuthentication?: boolean }) => {
        if (asks(options) && biometrics === 'cancel') {
          return Promise.reject(new Error('User canceled the authentication'));
        }
        items.set(key, value);
        return Promise.resolve();
      },
    ),
    deleteItemAsync: jest.fn((key: string) => {
      items.delete(key);
      return Promise.resolve();
    }),
    __reset: () => {
      items.clear();
      biometrics = 'match';
    },
    __setBiometrics: (answer: typeof biometrics) => {
      biometrics = answer;
    },
  };
});

// The device's biometrics: strong ones enrolled, and the prompt confirmed, unless a test says.
jest.mock('expo-local-authentication', () => ({
  SecurityLevel: { NONE: 0, SECRET: 1, BIOMETRIC_WEAK: 2, BIOMETRIC_STRONG: 3 },
  getEnrolledLevelAsync: jest.fn(() => Promise.resolve(3)),
  authenticateAsync: jest.fn(() => Promise.resolve({ success: true })),
}));

// The device's network comes from native code; tests start online and drive changes themselves.
jest.mock('expo-network', () => ({
  getNetworkStateAsync: jest.fn(() =>
    Promise.resolve({ isConnected: true, isInternetReachable: true }),
  ),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));

// Where the device is comes from native code: allowed, and at a synthetic place, unless a test says.
jest.mock('expo-location', () => ({
  Accuracy: { High: 4 },
  requestForegroundPermissionsAsync: jest.fn(() => Promise.resolve({ granted: true })),
  getCurrentPositionAsync: jest.fn(() =>
    Promise.resolve({ coords: { latitude: 30.1, longitude: 31.2, accuracy: 12 } }),
  ),
}));

// No test opens a real connection: `tests/utils/liveSocket.ts` answers for the server.
globalThis.WebSocket = jest.requireActual<typeof import('./tests/utils/fakeWebSocket')>(
  './tests/utils/fakeWebSocket',
).FakeWebSocket as unknown as typeof WebSocket;

// The device's files live in memory, reset by `resetDeviceFiles` (`tests/utils/fakeFileSystem.ts`).
jest.mock('expo-file-system', () => jest.requireActual<object>('./tests/utils/fakeFileSystem'));

// The pickers are the system's own screens: a test says what the user chose; nothing, at first.
jest.mock('expo-document-picker', () => ({
  getDocumentAsync: jest.fn(() => Promise.resolve({ canceled: true, assets: null })),
}));
jest.mock('expo-image-picker', () => ({
  requestCameraPermissionsAsync: jest.fn(() => Promise.resolve({ granted: true })),
  launchCameraAsync: jest.fn(() => Promise.resolve({ canceled: true, assets: null })),
  launchImageLibraryAsync: jest.fn(() => Promise.resolve({ canceled: true, assets: null })),
}));

// The camera is a native view: allowed, unless a test says, and it reads what a test hands it
// (`tests/utils/fakeCamera.tsx`).
jest.mock('expo-camera', () => jest.requireActual<object>('./tests/utils/fakeCamera'));

// Worklets run on a device's UI thread; here they are plain functions, and animations jump to their
// end, so a test sees what the user sees once they finish.
jest.mock('react-native-worklets', () =>
  jest.requireActual<object>('react-native-worklets/src/mock'),
);
// Reanimated's own mock still starts its native side, which isn't there (4.7.1).
jest.mock('react-native-reanimated/src/initializers', () => ({
  initializeReanimatedModule: () => undefined,
}));
// expo-router's testing library mocks Reanimated from `/mock` again, so the change goes there.
jest.mock('react-native-reanimated/mock', () => ({
  ...jest.requireActual<object>('react-native-reanimated/mock'),
  useSharedValue: jest.requireActual<typeof import('./tests/utils/sharedValue')>(
    './tests/utils/sharedValue',
  ).useFakeSharedValue,
}));
jest.mock('react-native-reanimated', () => ({
  __esModule: true,
  ...jest.requireMock<object>('react-native-reanimated/mock'),
}));

// The device's vibrator.
jest.mock('expo-haptics', () => ({
  ImpactFeedbackStyle: { Light: 'light', Medium: 'medium' },
  NotificationFeedbackType: { Success: 'success' },
  selectionAsync: jest.fn(() => Promise.resolve()),
  impactAsync: jest.fn(() => Promise.resolve()),
  notificationAsync: jest.fn(() => Promise.resolve()),
}));
