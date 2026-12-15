// Test-only replacements for native modules that Jest can't load.
import mockAsyncStorage from '@react-native-async-storage/async-storage/jest/async-storage-mock';

jest.mock('@react-native-async-storage/async-storage', () => mockAsyncStorage);

// expo-crypto's UUIDs come from native code; Node's Web Crypto makes the same kind in tests.
jest.mock('expo-crypto', () => ({
  ...jest.requireActual<object>('expo-crypto'),
  randomUUID: () => globalThis.crypto.randomUUID(),
}));
