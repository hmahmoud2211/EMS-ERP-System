import { useQuery } from '@tanstack/react-query';

import { filesApi } from '@/api';

// The API signs a URL for five minutes (API_CONVENTIONS §11): a new one is asked for before that.
const GOOD_FOR = 4 * 60_000;

/**
 * A short-lived URL to show a file from, such as a photo, held in memory only while something
 * shows it. Null until it arrives, and for a file that can't be shown: one still being checked, or
 * one the user may not see.
 */
export function useFileUrl(fileId: string | null | undefined): string | null {
  const query = useQuery({
    queryKey: ['file-url', fileId],
    queryFn: () => filesApi.downloadUrl(fileId ?? ''),
    enabled: Boolean(fileId),
    staleTime: GOOD_FOR,
    gcTime: 0,
    retry: false,
  });
  return query.data ?? null;
}
