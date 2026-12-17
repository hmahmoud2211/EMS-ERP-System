import Constants from 'expo-constants';
import { Platform } from 'react-native';

/** Where the API runs on the development machine (README). */
const DEVELOPMENT_API_PORT = 8000;

/** A host on this machine or its own network; a tunnel's name carries only Metro's port. */
const LOCAL_HOST = /^(localhost|[\w-]+\.local|\d{1,3}(\.\d{1,3}){3})$/i;

export const API_TIMEOUT_MS = 30_000;

/**
 * The local API, on the machine that Expo serves this app from (D-120): a phone loads the app
 * from that machine's address, so the API is there too, whatever address the network gave it.
 */
function developmentApiUrl(servedFrom: string | undefined): string {
  const host = servedFrom?.split(':')[0] ?? '';
  const machine = LOCAL_HOST.test(host) ? host : 'localhost';
  return `http://${machine}:${DEVELOPMENT_API_PORT}/api/v1`;
}

/**
 * The API's base URL for this build, from `EXPO_PUBLIC_API_URL` (D-079). Development may fall
 * back to the local API; any other build must name an HTTPS URL (Rule §16).
 */
export function resolveApiBaseUrl(
  configured: string | undefined,
  development: boolean,
  servedFrom: string | undefined = Constants.expoConfig?.hostUri,
): string {
  const url = configured?.trim() || (development ? developmentApiUrl(servedFrom) : '');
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
