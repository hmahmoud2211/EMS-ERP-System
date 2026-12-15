import AsyncStorage from '@react-native-async-storage/async-storage';
import { createJSONStorage } from 'zustand/middleware';

/**
 * Storage for non-sensitive preferences (theme, language): AsyncStorage, unencrypted. Credentials
 * never go here; they live in SecureStore (SECURITY §15).
 */
export const preferencesStorage = createJSONStorage(() => AsyncStorage);
