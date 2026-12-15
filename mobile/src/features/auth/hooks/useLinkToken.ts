import { useLocalSearchParams } from 'expo-router';

/** The single-use token of an email's link (`?token=`), or null when the link has none. */
export function useLinkToken(): string | null {
  const { token } = useLocalSearchParams<{ token?: string | string[] }>();
  return typeof token === 'string' && token.length > 0 ? token : null;
}
