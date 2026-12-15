import Constants from 'expo-constants';
import { Platform } from 'react-native';

/** The local API on the development machine; the iOS simulator shares its network. */
const DEVELOPMENT_API_URL = 'http://localhost:8000/api/v1';

export const API_TIMEOUT_MS = 30_000;

/**
 * The API's base URL for this build, from `EXPO_PUBLIC_API_URL` (D-079). Development may fall
 * back to the local API; any other build must name an HTTPS URL (Rule §16).
 */
export function resolveApiBaseUrl(configured: string | undefined, development: boolean): string {
  const url = configured?.trim() || (development ? DEVELOPMENT_API_URL : '');
  if (!url) throw new Error('EXPO_PUBLIC_API_URL is not set for this build.');
  if (!development && !url.startsWith('https://')) {
    throw new Error('EXPO_PUBLIC_API_URL must use HTTPS outside development.');
  }
  return url.replace(/\/+$/, '');
}

/** The live connection's URL beside the API's (API_CONVENTIONS §14): `wss://` wherever it is HTTPS. */
export function liveUrl(baseUrl: string): string {
  return `${baseUrl.replace(/^http/i, 'ws')}/ws`;
}

/** The API's host, such as `erp.example.com`, as the About screen shows it for support. */
export function serverHost(baseUrl: string): string {
  // React Native's URL can't read `host`, so the base URL is split by hand.
  return /^[a-z]+:\/\/([^/]+)/i.exec(baseUrl)?.[1] ?? baseUrl;
}

/** The app's version and platform, which the API checks against its minimums (API_CONVENTIONS §1). */
export function clientHeaders(): Record<string, string> {
  const headers: Record<string, string> = {};
  const version = Constants.expoConfig?.version;
  if (version) headers['X-Client-Version'] = version;
  if (Platform.OS === 'ios' || Platform.OS === 'android')
    headers['X-Client-Platform'] = Platform.OS;
  return headers;
}
